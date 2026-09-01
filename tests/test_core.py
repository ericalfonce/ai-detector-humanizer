import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pytest

from core.detector import detect
from core.humanizer import humanize

AI_SAMPLE = (
    "It is important to note that in today's fast-paced world, we must delve "
    "into the landscape of modern work. Furthermore, a myriad of challenges "
    "cannot be overstated. It is essential to leverage robust and seamless "
    "solutions to enhance your workflow. Moreover, we must unlock the "
    "potential of innovative technologies. In conclusion, this comprehensive "
    "approach plays a crucial role in navigating the landscape."
)

HUMAN_SAMPLE = (
    "I got up early and made coffee. The dog wanted out, so I let him run in "
    "the yard. Honestly, I didn't really feel like doing much today, so I "
    "just hung around and read a bit. By noon the sun was high and it got "
    "hotter than I expected. I'm glad we took it slow for once."
)


def test_cliche_detection_fires():
    r = detect(AI_SAMPLE)
    assert r.score > 40
    assert r.flagged_phrases
    assert len(r.flagged_phrases) >= 3


def test_plain_text_scores_low():
    r = detect(HUMAN_SAMPLE)
    assert r.score < 40
    assert r.verdict in ("likely human", "mixed")


def test_humanize_lowers_score():
    r_before = detect(AI_SAMPLE)
    out = humanize(AI_SAMPLE, seed=1)
    r_after = detect(out)
    assert r_after.score < r_before.score


def test_no_duplicate_prepositions():
    out = humanize(AI_SAMPLE, seed=2)
    assert "of of" not in out
    assert "in in" not in out
    assert "to to" not in out
    assert "for for" not in out


def test_sentences_stay_capitalized():
    out = humanize(AI_SAMPLE, seed=3)
    pieces = [p.strip() for p in out.replace("\n", " ").split(".") if p.strip()]
    for piece in pieces:
        first = piece.lstrip()[0]
        assert first.isupper(), f"Uncapitalized sentence start: {piece!r}"


def test_detector_returns_struct():
    r = detect(AI_SAMPLE)
    assert 0 <= r.score <= 100
    assert isinstance(r.signals, dict)
    assert isinstance(r.flagged_phrases, list)
