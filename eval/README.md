# Evaluation Harness

Measures `core.detect()` against labeled samples so we can tune weights from
**ground truth only** — never against an external tool's score.

## Layout

```
eval/
  samples/human/   known human-written text (varied register)
  samples/ai/      known AI-generated text (raw, unedited)
  run_eval.py      loads samples, runs core.detect(), computes metrics,
                   writes report.md
  report.md        generated output (gitignored) — do not commit
  README.md
```

## How it works

- Every `.txt` under `samples/{human,ai}` is run through `core.detect()`.
- Prediction = verdict at the existing **40/70 bands** (`likely AI`).
- **Positive class = "likely AI"**; `likely human` and `mixed` are negative.
- Metrics: accuracy, precision, recall, F1 (plus TP/FP/FN/TN).
- Results broken out per category so false positives clustering on
  formal/ESL text (the bias we specifically want to avoid) are visible.

## Categories & grouping

Each sample has a `Category:` line in its header. `run_eval.py` maps tags to
report groups so the formal/ESL human samples and formal/letter AI samples
land in the same "formal/ESL" group:

| file tag    | report group |
|-------------|--------------|
| `formal_esl` | formal/ESL  |
| `formal_letter` | formal/ESL |
| `casual`    | casual       |
| `essay`     | essay        |

An unknown tag falls back to the raw tag name.

## Seed samples

15 human + 15 AI placeholder files:
- 5 formal/ESL-style human (certificate request, leave, bill complaint,
  tuition payment, reference request)
- 5 casual human (personal emails / notes)
- 5 native essay-style human (library, market, notebook, bicycle, waiting room)
- 5 AI on formal/letter topics, 5 on casual topics, 5 on essay topics

All are marked **`REPLACE WITH REAL SAMPLE`** in a header comment — they are
realistic but synthetic content meant to be swapped out. **Replace them with
real, labeled text before trusting any conclusions.**

## Run

```
python -m eval.run_eval            # summary table
python -m eval.run_eval --verbose  # also print full signal breakdown per sample
```

Report is written to `eval/report.md`.

## Defaults / assumptions (note)

- Threshold = the existing 40/70 verdict bands, unchanged; `mixed` counts as
  **negative** (not "likely AI").
- No weights in `core/detector.py` are modified by this harness. Tune manually
  from the report.
- Stdlib only (plus `core`).
