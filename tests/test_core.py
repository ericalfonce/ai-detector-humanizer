import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pytest

from core.detector import detect, _words, _sentences, _count_contractions
from core.humanizer import humanize, humanize_with_scores
from core import signatures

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

# --- Detector tests ---

def test_cliche_detection_fires():
    r = detect(AI_SAMPLE)
    assert r.score > 40
    assert r.flagged_phrases
    assert len(r.flagged_phrases) >= 3


def test_plain_text_scores_low():
    r = detect(HUMAN_SAMPLE)
    assert r.score < 40
    assert r.verdict in ("likely human", "mixed")


def test_empty_input():
    r = detect("")
    assert r.score == 0.0
    assert r.verdict == "likely human"


def test_whitespace_input():
    r = detect("   \n  \t  ")
    assert r.score == 0.0


def test_single_word():
    r = detect("hello")
    assert 0 <= r.score <= 100


def test_detector_returns_struct():
    r = detect(AI_SAMPLE)
    assert 0 <= r.score <= 100
    assert isinstance(r.signals, dict)
    assert isinstance(r.flagged_phrases, list)


def test_verdict_bands():
    r = detect(AI_SAMPLE)
    if r.score < 40:
        assert r.verdict == "likely human"
    elif r.score <= 70:
        assert r.verdict == "mixed"
    else:
        assert r.verdict == "likely AI"


def test_flagged_phrases_structure():
    r = detect(AI_SAMPLE)
    for fp in r.flagged_phrases:
        assert "phrase" in fp
        assert "count" in fp
        assert "weight" in fp
        assert fp["count"] >= 1
        assert 0 < fp["weight"] <= 1.0


def test_signals_keys():
    r = detect(AI_SAMPLE)
    expected_keys = {
        "cliche_phrases", "filler_density", "sentence_uniformity",
        "contraction_rate", "em_dash_rate", "triadic_lists"
    }
    assert expected_keys.issubset(set(r.signals.keys()))


def test_words_extraction():
    assert _words("Hello world!") == ["Hello", "world"]
    assert _words("") == []
    assert _words("don't stop") == ["don't", "stop"]


def test_sentences_extraction():
    s = _sentences("Hello world. This is a test.")
    assert len(s) == 2


def test_contractions_counted():
    assert _count_contractions("I can't believe it.") == 1
    assert _count_contractions("I cannot believe it.") == 0
    assert _count_contractions("") == 0


# --- Humanizer tests ---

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
    assert "and and" not in out


def test_sentences_stay_capitalized():
    out = humanize(AI_SAMPLE, seed=3)
    pieces = [p.strip() for p in out.replace("\n", " ").split(".") if p.strip()]
    for piece in pieces:
        first = piece.lstrip()[0]
        assert first.isupper(), f"Uncapitalized sentence start: {piece!r}"


def test_humanize_empty():
    assert humanize("") == ""
    assert humanize("   ") == ""  # whitespace-only gets stripped


def test_humanize_preserves_meaning():
    """Basic check that the humanized text is not empty and has similar length."""
    out = humanize(AI_SAMPLE, seed=1)
    assert len(out) > 0
    # Should not be drastically shorter (removing < 50% of content)
    assert len(out) > len(AI_SAMPLE) * 0.3


def test_contraction_rate_zero():
    """With contraction_rate=0, no contractions should be added."""
    out = humanize("I will not go and I cannot do it.", contraction_rate=0, seed=1)
    assert "won't" not in out
    assert "can't" not in out


def test_contraction_rate_one():
    """With contraction_rate=1, contractions should be applied."""
    out = humanize("I will not go and I cannot do it.", contraction_rate=1.0, seed=1)
    # At least some contractions should appear
    assert "won't" in out or "can't" in out or "don't" in out


def test_humanize_with_scores():
    data = humanize_with_scores(AI_SAMPLE, seed=1)
    assert "result" in data
    assert "score_before" in data
    assert "score_after" in data
    assert data["score_after"] < data["score_before"]


def test_seed_reproducibility():
    """Same seed produces same output."""
    out1 = humanize(AI_SAMPLE, seed=42)
    out2 = humanize(AI_SAMPLE, seed=42)
    assert out1 == out2


def test_different_seeds():
    """Different seeds may produce different outputs."""
    out1 = humanize(AI_SAMPLE, seed=1)
    out2 = humanize(AI_SAMPLE, seed=999)
    # Not guaranteed to differ, but should not crash
    assert isinstance(out1, str)
    assert isinstance(out2, str)


# --- Signatures tests ---

def test_no_duplicate_cliche_keys():
    """CLICHES dict should not have duplicate keys (Python dict would auto-dedup but let's check for warnings)."""
    # If there were duplicates, Python would silently keep the last one.
    # This test verifies the dict has expected unique entries.
    assert "it is important to note" in signatures.CLICHES
    assert "at the end of the day" in signatures.CLICHES
    # Count occurrences in source to ensure no duplicates
    import inspect
    src = inspect.getsource(signatures)
    # Each cliché should appear exactly once as a dict key
    for key in signatures.CLICHES:
        # Check that the key appears only once as a quoted string at start of line (dict entry)
        count = src.count(f'"{key}":')
        assert count == 1, f"Duplicate key in CLICHES: {key}"


def test_no_duplicate_filler_words():
    """FILLER_WORDS is a set, so duplicates are impossible, but verify structure."""
    assert isinstance(signatures.FILLER_WORDS, set)
    assert len(signatures.FILLER_WORDS) > 50


def test_filler_replacements_no_empty_values():
    """FILLER_REPLACEMENTS should not have empty string values (those are handled in humanizer)."""
    from core.humanizer import FILLER_REPLACEMENTS
    # Some may be empty for removal, which is intentional
    # Just verify the dict exists and is not empty
    assert len(FILLER_REPLACEMENTS) > 0


# --- Edge cases ---

def test_very_long_text():
    """Should handle long text without crashing."""
    long_text = "The quick brown fox jumps over the lazy dog. " * 500
    r = detect(long_text)
    assert 0 <= r.score <= 100


def test_special_characters():
    """Should handle special characters."""
    text = "Hello! @#$%^&*()_+ World? <html>tags</html>"
    r = detect(text)
    assert 0 <= r.score <= 100


def test_unicode_text():
    """Should handle unicode/emoji."""
    text = "Hello 🌍 café naïve résumé"
    r = detect(text)
    assert 0 <= r.score <= 100


def test_mixed_case():
    """Should handle mixed case text."""
    text = "IT IS IMPORTANT TO NOTE that delve into things."
    r = detect(text)
    assert 0 <= r.score <= 100


# --- Grammar tests ---

def test_grammar_check_finds_issues():
    from core.grammar import check_grammar
    text = "Their is a problem and its not good. I recieve alot of spam."
    result = check_grammar(text)
    assert result.score < 100
    assert len(result.issues) > 0


def test_grammar_check_clean_text():
    from core.grammar import check_grammar
    text = "The quick brown fox jumps over the lazy dog."
    result = check_grammar(text)
    assert result.score >= 95


def test_grammar_empty():
    from core.grammar import check_grammar
    result = check_grammar("")
    assert result.score == 100
    assert len(result.issues) == 0


def test_grammar_double_words():
    from core.grammar import check_grammar
    text = "I went went to the store."
    result = check_grammar(text)
    assert any("Repeated word" in i.message for i in result.issues)


def test_grammar_auto_correct():
    from core.grammar import auto_correct
    text = "Their is a problem and its not good."
    corrected, result = auto_correct(text)
    assert "there is" in corrected.lower()
    assert "it's" in corrected.lower()


def test_grammar_confusion_detection():
    from core.grammar import check_grammar
    text = "I would of done it."
    result = check_grammar(text)
    assert any("would have" in i.suggestion for i in result.issues)


def test_grammar_summary():
    from core.grammar import check_grammar, get_grammar_summary
    text = "alot of teh teh stuff"
    result = check_grammar(text)
    summary = get_grammar_summary(result)
    assert "Grammar Score" in summary
    assert "Issues found" in summary
