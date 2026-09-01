"""Optional perplexity-based signal (sketch, not implemented).

Intended to eventually score average token log-probability using a small
local model (e.g. GPT-2 via `transformers`) as an extra signal for the
detector. This is backend-agnostic plumbing that will let us optionally add
a perplexity feature to core.detector.detect().

------ IMPORTANT CALIBRATION NOTE ------
If this is ever implemented, it MUST be calibrated against eval/samples
(labeled ground truth), NOT against the score of any external commercial
tool. The literature (Stanford / Liang et al. 2023, "GPT detectors are biased
against non-native English writers") shows perplexity-based detectors produce
a ~61% false-positive rate on non-native and formal English precisely because
such writing is simple and predictable, which lowers perplexity and makes it
look machine-like. Matching a competitor's number is a known failure mode,
not a target. Tune only against our labeled samples. See eval/README.md.
--------------------------------------
"""


def perplexity_score(text: str) -> float:
    """Return an average token log-probability / perplexity score.

    Not yet implemented. This is gated behind an optional import so that
    `pip install -r requirements.txt` (the non-ML path) works without
    transformers/torch. When transformers + torch are present, this should
    load a small local model (e.g. distilgpt2 / gpt2) and return a score.

    Raises:
        NotImplementedError: always, until calibrated and implemented.
    """
    # TODO: load model lazily inside a try/except, e.g.
    #   try:
    #       from transformers import AutoTokenizer, AutoModelForCausalLM
    #   except ImportError:
    #       raise
    # The score must be calibrated against eval/samples ground truth before
    # it is wired into core.detector. Never calibrate against an external
    # tool's score (see note above).
    raise NotImplementedError(
        "perplexity_score is not implemented yet. See the module docstring "
        "for calibration guidance (eval/samples ground truth only)."
    )
