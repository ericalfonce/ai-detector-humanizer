import os
import time
import logging
from collections import defaultdict
from threading import Lock

from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field, field_validator

from core.detector import detect
from core.humanizer import humanize_with_scores
from core.grammar import check_grammar, auto_correct, get_grammar_summary

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(title="AI Detector + Humanizer API", version="2.0.0")

# CORS: restrict to specific origins in production, allow localhost for dev
ALLOWED_ORIGINS = os.environ.get(
    "ALLOWED_ORIGINS", "http://localhost:8080,http://127.0.0.1:8080"
).split(",")

app.add_middleware(
    CORSMiddleware,
    allow_origins=ALLOWED_ORIGINS,
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type"],
    max_age=3600,
)

# Simple in-memory rate limiter (per IP)
_rate_limit_lock = Lock()
_rate_limits: dict[str, list[float]] = defaultdict(list)
RATE_LIMIT_MAX_REQUESTS = 30  # per minute
RATE_LIMIT_WINDOW = 60  # seconds

# Max text length to prevent abuse
MAX_TEXT_LENGTH = 50_000  # characters


def _check_rate_limit(ip: str) -> bool:
    """Returns True if request is allowed, False if rate limited."""
    now = time.time()
    with _rate_limit_lock:
        timestamps = _rate_limits[ip]
        # Remove old timestamps outside the window
        cutoff = now - RATE_LIMIT_WINDOW
        _rate_limits[ip] = [t for t in timestamps if t > cutoff]
        if len(_rate_limits[ip]) >= RATE_LIMIT_MAX_REQUESTS:
            return False
        _rate_limits[ip].append(now)
        return True


@app.middleware("http")
async def rate_limit_middleware(request: Request, call_next):
    ip = request.client.host if request.client else "unknown"
    if not _check_rate_limit(ip):
        logger.warning(f"Rate limit exceeded for IP: {ip}")
        return JSONResponse(
            status_code=429,
            content={"error": "Too many requests. Please slow down."},
            headers={"Retry-After": "60"},
        )
    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    return response


class DetectRequest(BaseModel):
    text: str = Field(..., min_length=1, max_length=MAX_TEXT_LENGTH)

    @field_validator("text")
    @classmethod
    def validate_text(cls, v: str) -> str:
        if not v.strip():
            raise ValueError("Text cannot be empty or whitespace only")
        return v


class HumanizeRequest(BaseModel):
    text: str = Field(..., min_length=1, max_length=MAX_TEXT_LENGTH)
    contraction_rate: float = Field(default=0.7, ge=0.0, le=1.0)
    seed: int | None = None

    @field_validator("text")
    @classmethod
    def validate_text(cls, v: str) -> str:
        if not v.strip():
            raise ValueError("Text cannot be empty or whitespace only")
        return v


class GrammarRequest(BaseModel):
    text: str = Field(..., min_length=1, max_length=MAX_TEXT_LENGTH)
    auto_fix: bool = Field(default=False)

    @field_validator("text")
    @classmethod
    def validate_text(cls, v: str) -> str:
        if not v.strip():
            raise ValueError("Text cannot be empty or whitespace only")
        return v


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/detect")
def detect_endpoint(req: DetectRequest, request: Request):
    try:
        ip = request.client.host if request.client else "unknown"
        logger.info(f"Detect request from {ip}, text length: {len(req.text)}")
        result = detect(req.text)
        return {
            "score": result.score,
            "verdict": result.verdict,
            "signals": result.signals,
            "flagged_phrases": result.flagged_phrases,
            "ai_model_guess": result.ai_model_guess,
            "ai_confidence": result.ai_confidence,
            "checked_with": result.checked_with,
            "confidence_level": result.confidence_level,
        }
    except Exception as e:
        logger.error(f"Detect error: {e}")
        raise HTTPException(status_code=500, detail="An error occurred processing your request")


@app.post("/humanize")
def humanize_endpoint(req: HumanizeRequest, request: Request):
    try:
        ip = request.client.host if request.client else "unknown"
        logger.info(f"Humanize request from {ip}, text length: {len(req.text)}")
        return humanize_with_scores(
            req.text, contraction_rate=req.contraction_rate, seed=req.seed
        )
    except Exception as e:
        logger.error(f"Humanize error: {e}")
        raise HTTPException(status_code=500, detail="An error occurred processing your request")


@app.post("/grammar")
def grammar_endpoint(req: GrammarRequest, request: Request):
    try:
        ip = request.client.host if request.client else "unknown"
        logger.info(f"Grammar check request from {ip}, text length: {len(req.text)}")

        if req.auto_fix:
            corrected, result = auto_correct(req.text)
            return {
                "original": req.text,
                "corrected": corrected,
                "score": result.score,
                "issues": [
                    {
                        "type": issue.type,
                        "message": issue.message,
                        "suggestion": issue.suggestion,
                        "original": issue.original,
                        "category": issue.category,
                    }
                    for issue in result.issues
                ],
                "stats": result.stats,
                "summary": get_grammar_summary(result),
            }
        else:
            result = check_grammar(req.text)
            return {
                "score": result.score,
                "issues": [
                    {
                        "type": issue.type,
                        "message": issue.message,
                        "suggestion": issue.suggestion,
                        "original": issue.original,
                        "category": issue.category,
                    }
                    for issue in result.issues
                ],
                "corrections": result.corrections,
                "stats": result.stats,
                "summary": get_grammar_summary(result),
            }
    except Exception as e:
        logger.error(f"Grammar error: {e}")
        raise HTTPException(status_code=500, detail="An error occurred processing your request")


@app.exception_handler(HTTPException)
async def http_exception_handler(request: Request, exc: HTTPException):
    return JSONResponse(
        status_code=exc.status_code,
        content={"error": exc.detail},
    )
