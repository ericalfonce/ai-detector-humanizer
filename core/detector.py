"""Heuristic AI-text detection.

.. note::
    This is a **heuristic, statistical signal-blender**, not proof. A human
    can write formulaically and trigger it; an AI can be edited to pass it.
    It is intended as a rough screening aid and writing-quality check, not an
    academic or legal determination of authorship. Expect false positives on
    formulaic human writing (reports, essays, corporate prose) and false
    negatives on heavily-edited or plain AI text.
"""

from dataclasses import dataclass, field
import re
import statistics

from . import signatures

HUMAN_FILLER_BASELINE = 0.01  # ~1% of words expected in natural prose


@dataclass
class DetectionResult:
    score: float  # 0 - 100
    verdict: str  # "likely human" | "mixed" | "likely AI"
    signals: dict = field(default_factory=dict)
    flagged_phrases: list = field(default_factory=list)


def _words(text: str) -> list:
    return re.findall(r"[A-Za-z']+", text)


def _sentences(text: str) -> list:
    parts = re.split(r"(?<=[.!?])\s+", text.strip())
    return [p for p in parts if len(_words(p)) >= 2]


def _count_occurrences(text: str, phrase: str) -> int:
    return len(re.findall(re.escape(phrase), text, flags=re.IGNORECASE))


def _count_contractions(text: str) -> int:
    return len(re.findall(
        r"\b(can't|won't|don't|doesn't|didn't|isn't|aren't|wasn't|weren't|"
        r"haven't|hasn't|hadn't|i'm|i've|i'll|i'd|you're|you've|you'll|"
        r"we're|we've|we'll|they're|they've|they'll|that's|it's|he's|she's|"
        r"let's|there's|here's|what's|who's|shouldn't|wouldn't|couldn't|"
        r"mustn't|ain't|gonna|wanna|kinda|sorta|gotta|dunno)\b",
        text, flags=re.IGNORECASE))


def _sentence_len_variance(sentences: list) -> float:
    if not sentences:
        return 0.0
    lengths = [len(s.split()) for s in sentences]
    if len(lengths) < 2:
        return 0.0
    return statistics.pstdev(lengths)


def _triadic_frequency(text: str) -> float:
    """Count 'A, B, and C' lists per sentence. Returns rate per sentence."""
    cnt = 0
    for sentence in _sentences(text):
        inner = re.sub(r"[^A-Za-z,\s]", "", sentence)
        if re.search(r"\w+,\s*\w+,\s*and\s+\w+", inner):
            cnt += 1
    sentences = _sentences(text)
    return cnt / len(sentences) if sentences else 0.0


def _em_dash_rate(text: str) -> float:
    dashes = len(re.findall(r"[—–]", text))
    words = _words(text)
    return dashes / len(words) if words else 0.0


def detect(text: str) -> DetectionResult:
    if not text or not text.strip():
        return DetectionResult(0.0, "likely human", {"note": "empty input"}, [])

    words = _words(text)
    sentences = _sentences(text)
    word_count = len(words)
    signals = {}
    score = 0.0

    # --- Signal 1: cliche phrase matches (diminishing weight per repeat) ---
    flagged_phrases = []
    cliche_contribution = 0.0
    for phrase, weight in signatures.CLICHES.items():
        n = _count_occurrences(text, phrase)
        if n == 0:
            continue
        # First occurrence counts full weight; repeats decay.
        cliche_contribution += sum(weight * (0.6 ** i) for i in range(n))
        flagged_phrases.append({"phrase": phrase, "count": n, "weight": weight})
    signal1 = min(100.0, cliche_contribution * 6.0)
    score += signal1 * 0.34
    signals["cliche_phrases"] = round(signal1, 1)

    # --- Signal 2: filler-word density vs human baseline ---
    filler = sum(1 for w in words if w.lower() in signatures.FILLER_WORDS)
    density = filler / word_count
    excess = max(0.0, density - HUMAN_FILLER_BASELINE)
    signal2 = min(100.0, (excess / 0.03) * 100.0)
    score += signal2 * 0.21
    signals["filler_density"] = round(density * 100, 2)

    # --- Signal 3: sentence-length uniformity (low variance = AI-like) ---
    if len(sentences) >= 3:
        var = _sentence_len_variance(sentences)
        # Lower variance -> higher signal. Threshold: below ~3.5 words sd.
        signal3 = min(100.0, max(0.0, (3.5 - var) / 3.5) * 100.0)
    else:
        signal3 = 0.0
    score += signal3 * 0.15
    signals["sentence_uniformity"] = round(signal3, 1)

    # --- Signal 4: contraction rate (low = AI-like) ---
    contractions = _count_contractions(text)
    contraction_rate = contractions / word_count
    # Human writing tends to be >= ~0.02 contractions/word. Below that -> signal.
    signal4 = min(100.0, max(0.0, (0.02 - contraction_rate) / 0.02) * 100.0)
    score += signal4 * 0.15
    signals["contraction_rate"] = round(contraction_rate * 100, 2)

    # --- Signal 5: em-dash / aside overuse ---
    dash_rate = _em_dash_rate(text)
    signal5 = min(100.0, dash_rate / 0.02 * 100.0)
    score += signal5 * 0.08
    signals["em_dash_rate"] = round(dash_rate * 100, 2)

    # --- Signal 6: triadic listing frequency ---
    triadic = _triadic_frequency(text)
    signal6 = min(100.0, triadic / 0.30 * 100.0)
    score += signal6 * 0.07
    signals["triadic_lists"] = round(triadic, 2)

    # Blend and clamp
    final = max(0.0, min(100.0, score))

    if final < 40:
        verdict = "likely human"
    elif final <= 70:
        verdict = "mixed"
    else:
        verdict = "likely AI"

    return DetectionResult(round(final, 1), verdict, signals, flagged_phrases)
