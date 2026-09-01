# AI Text Detector + Humanizer

Open-source, dependency-light AI-text detector and writing-quality humanizer.

- **`core/`** — detection + rewrite logic. Pure Python, no web deps, no ML, no
  external API calls.
- **`api/`** — FastAPI wrapper around `core`.
- **`cli.py`** — Click command-line interface.
- **`web/`** — plain HTML/JS SPA (no build step) against the local API.
- **`extension/`** — Chrome Manifest V3 popup against the local API.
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
- API CORS allows `*` for **local dev only**; restrict to your own origin before
  any production deployment.
- No ML models, no external services — everything runs locally.

## Run

### 1. Start the API (required by web + extension)

```
uvicorn api.main:app --reload --port 8000
```

Health check: <http://localhost:8000/health>

### 2. CLI

```
# Detect
python cli.py detect "It is important to note that we must leverage robust solutions."
python cli.py detect --file input.txt --json

# Humanize
python cli.py humanize "It is important to note that we must leverage robust solutions."
python cli.py humanize --file draft.txt --out cleaned.txt --contraction-rate 0.7
```

### 3. Web app

Start the API (step 1), then open `web/index.html` in a browser (no build step).
Or serve it:

```
python -m http.server 8080 --directory web
```

Then visit <http://localhost:8080>.

### 4. Chrome extension

See `extension/README.md` — load the `extension/` folder unpacked at
`chrome://extensions` with Developer mode on (API must be running).

## Tests

```
python -m pytest tests -v
```
