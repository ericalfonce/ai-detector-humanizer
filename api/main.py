from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from core.detector import detect
from core.humanizer import humanize_with_scores

app = FastAPI(title="AI Detector + Humanizer API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # local dev only; restrict in production
    allow_methods=["*"],
    allow_headers=["*"],
)


class DetectRequest(BaseModel):
    text: str


class HumanizeRequest(BaseModel):
    text: str
    contraction_rate: float = Field(default=0.7, ge=0.0, le=1.0)
    seed: int | None = None


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/detect")
def detect_endpoint(req: DetectRequest):
    result = detect(req.text)
    return {
        "score": result.score,
        "verdict": result.verdict,
        "signals": result.signals,
        "flagged_phrases": result.flagged_phrases,
    }


@app.post("/humanize")
def humanize_endpoint(req: HumanizeRequest):
    return humanize_with_scores(
        req.text, contraction_rate=req.contraction_rate, seed=req.seed
    )
