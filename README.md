# AI Text Detector + Humanizer

Open-source, dependency-light AI-text detector and writing-quality humanizer.

- **`core/`** — detection + rewrite logic. Pure Python, no web deps, no ML, no
  external API calls.
- **`api/`** — FastAPI wrapper around `core`.
- **`cli.py`** — Click command-line interface.
- **`web/`** — single-page app, single file (`web/index.html`), Tailwind +
  Flowbite via CDN, no build step, against the local API.
- **`extension/`** — Chrome Manifest V3 popup against the local API.
- **`eval/`** — evaluation harness for tuning the detector against labeled
  ground truth only (see [Evaluation](#evaluation)).
- **`tests/`** — pytest suite.

## What it does

`core/detector.detect(text)` returns `DetectionResult(score 0–100, verdict,
signals, flagged_phrases)`. It blends six weighted signals (none dominant):

1. Stock cliché/transition phrase matches (weight decays per repeat)
2. Filler-word density vs a ~1% human baseline
3. Sentence-length uniformity (low variance → AI-like)
4. Contraction rate (low → AI-like)
5. Em-dash / aside overuse
6. Triadic "X, Y, and Z" listing frequency

**Verdict bands:** `<40` likely human, `40–70` mixed, `>70` likely AI.

`core/humanizer.humanize(...)` swaps flagged clichés for plain alternatives,
adds contractions probabilistically, replaces/trims filler words, splits some
long sentences, and fixes sentence-start capitalization. It avoids duplicate
prepositions (e.g. `harness the power of` → `use`, never `use of of`).

## Caveat / positioning

**This is a heuristic, not proof of authorship.** Expect false positives on
formulaic human writing (essays, reports, corporate prose). The humanizer is a
**writing-quality tool** for cleaning up your own drafts — it is **not** for
evading disclosure or authorship-verification requirements.

## Signals live in `core/signatures.py`

That file is intentionally a *living document*: as LLM output style drifts,
add new over-used phrases and adjust weights (0.1–1.0). Both the detector and
humanizer drive off the cliché/filler lists there.

## Install

Requires Python 3.11+ (developed/tested on 3.14). Standard library is used in
`core/`; the only third-party deps are the API/CLI/test tooling.

```
pip install -r requirements.txt
```

## Assumptions / defaults chosen (no clarifications needed)

- Weights and baseline constants (`filler ~1%`, contraction threshold `0.02/word`,
  variance threshold `3.5`, dash threshold `0.02/word`, triadic `0.30/sentence`)
  are sensible hand-tuned defaults; tune in `core/detector.py`.
- Filler words are *replaced* with plainer synonyms (or removed only when safe)
  rather than blindly deleted, to avoid breaking grammar.
- The humanizer takes a `seed` for reproducible randomized contractions/splits.
- API CORS allows `localhost:8080` by default for local dev; set `ALLOWED_ORIGINS`
  env var to restrict to your own origin before any production deployment.
- API rate limits to 30 requests/minute per IP with in-memory tracking.
- API accepts max 50,000 characters per request to prevent abuse.
- No ML models, no external services — everything runs locally.

## Run

### 1. Start the API (required by web + extension)

```bash
# Basic
uvicorn api.main:app --reload --port 8000

# With custom CORS origins
ALLOWED_ORIGINS="https://yourdomain.com" uvicorn api.main:app --port 8000
```

Health check: <http://localhost:8000/health>

### 2. CLI

```bash
# Detect
python cli.py detect "It is important to note that we must leverage robust solutions."
python cli.py detect --file input.txt --json

# Humanize
python cli.py humanize "It is important to note that we must leverage robust solutions."
python cli.py humanize --file draft.txt --out cleaned.txt --contraction-rate 0.7
```

### 3. Web app

Start the API (step 1), then serve the single-file SPA (`web/index.html`, no
build step):

```bash
python -m http.server 8080 --directory web
```

Then visit <http://localhost:8080>. Features:
- Dark/light mode toggle (persists in localStorage)
- Live character count (50K max)
- Ctrl+Enter to run detection
- Copy to clipboard / Download .txt buttons
- Clear button to reset

The app calls the local API from `web/index.html` — the base URL is the single `API_BASE` constant in the inline script.

### 4. Chrome extension

See `extension/README.md` — load the `extension/` folder unpacked at
`chrome://extensions` with Developer mode on (API must be running).

## Evaluation

`eval/run_eval.py` measures `core.detect()` against labeled samples so weights
can be tuned from **ground truth only** — never against an external tool's
score (research shows perplexity-based commercial detectors have a ~61%
false-positive rate on non-native/formal English; that is the failure mode we
avoid, not a target).

```
# Seed samples live in eval/samples/{human,ai} (currently placeholders marked
# "REPLACE WITH REAL SAMPLE" — swap in real labeled text before trusting results).
python -m eval.run_eval            # summary table -> eval/report.md (gitignored)
python -m eval.run_eval --verbose  # also print full signal breakdown per sample
```

See `eval/README.md` for defaults/assumptions. The balance between competing
signals should be tuned manually from the report; the harness does not modify
`core/detector.py`.

## Security

The API includes several security measures:

- **Rate limiting**: 30 requests/minute per IP (configurable in `api/main.py`)
- **Input validation**: Text limited to 50,000 characters, validated via Pydantic
- **CORS**: Restricted to `localhost:8080` by default; set `ALLOWED_ORIGINS` env var for production
- **Security headers**: `X-Content-Type-Options`, `X-Frame-Options`, `Referrer-Policy`
- **Error handling**: Generic error messages, no stack traces exposed
- **Logging**: All requests logged with IP and text length

### Production deployment checklist

- [ ] Set `ALLOWED_ORIGINS` to your actual domain(s)
- [ ] Run behind Nginx with HTTPS termination
- [ ] Review rate limits for your use case
- [ ] Consider adding authentication if exposing publicly

### Optional perplexity signal (sketch)

`core/perplexity_signal.py` stubs an optional perplexity feature and currently
raises `NotImplementedError`. To use it later, install the optional ML deps
separately — `pip install -r requirements.txt` works without them:

```
pip install -r requirements-optional.txt   # torch + transformers
```

## Tests

```
python -m pytest tests -v
```
