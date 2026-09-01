"""Humanize AI-ish text into more natural prose.

.. note::
    Positioning: this is a **writing-quality tool** for cleaning up one's own
    drafts and clarifying stilted text. It is NOT a tool for evading disclosure
    or authorship-verification requirements. If your school, employer, journal,
    or publisher requires you to disclose AI assistance, disclose it. Do not
    use this to misrepresent machine-generated work as your own.

Mechanism:
    - Swap flagged clichés for plain alternatives (with care not to leave
      duplicate prepositions, e.g. "harness the power of" -> "make use of",
      never "make use of of").
    - Add contractions probabilistically.
    - Trim filler words.
    - Split some long sentences on internal conjunctions for rhythm variety.
    - Fix sentence-start capitalization after swaps.
"""

import random
import re

from . import signatures

DEFAULT_SWAPS = {
    "delve into": "look into",
    "delving into": "looking into",
    "it is important to note": "it matters",
    "it's important to note": "it matters",
    "it is worth noting": "it's worth saying",
    "it should be noted": "you should know",
    "it cannot be overstated": "this matters a lot",
    "cannot be overstated": "matters a lot",
    "cannot be understated": "matters a lot",
    "in today's fast-paced world": "these days",
    "in today's digital age": "these days",
    "in today's world": "these days",
    "navigating the landscape": "working through the field",
    "navigate the landscape": "work through the field",
    "a myriad of": "a whole range of",
    "myriad of": "plenty of",
    "unlock the potential": "tap into",
    "unlock the power": "tap into",
    "boasts a": "has a",
    "boasting a": "has a",
    "furthermore": "also",
    "moreover": "also",
    "in conclusion": "to wrap up",
    "to sum up": "so",
    "in summary": "short version",
    "in essence": "basically",
    "at the heart of": "at the center of",
    "plays a crucial role": "really matters",
    "plays a vital role": "really matters",
    "plays a pivotal role": "really matters",
    "crucial role in": "important part in",
    "important role in": "part in",
    "game-changer": "big deal",
    "game changer": "big deal",
    "cutting-edge": "modern",
    "cutting edge": "modern",
    "state-of-the-art": "up to date",
    "world-class": "excellent",
    "best-in-class": "top quality",
    "revolutionize the way": "change how",
    "revolutionizes the way": "changes how",
    "transform the way": "change how",
    "next level": "much further",
    "seamless experience": "smooth time",
    "enhance your": "improve your",
    "elevate your": "improve your",
    "empower you": "help you",
    "empowering": "helpful",
    "in the realm of": "in the area of",
    "when it comes to": "when talking about",
    "it goes without saying": "obviously",
    "needless to say": "of course",
    "on the other hand": "but",
    "in addition": "also",
    "additionally": "also",
    "more importantly": "even better",
    "most importantly": "the big one",
    "in other words": "that is",
    "it is essential to": "you need to",
    "it is crucial to": "you need to",
    "it is imperative": "you must",
    "be that as it may": "still",
    "a wide range of": "many",
    "a broad range of": "many",
    "a variety of": "several",
    "an array of": "a range of",
    "a plethora of": "plenty of",
    "plethora of": "lots of",
    "delve": "look",
    "harness the power": "use",
    "harness the potential": "use",
    "tap into": "use",
    "ever-evolving": "changing",
    "ever changing": "changing",
    "dynamic landscape": "changing field",
    "the power of technology": "what technology can do",
    "unparalleled": "unique",
    "seamlessly": "smoothly",
    "streamline your": "simplify your",
    "first and foremost": "first",
    "last but not least": "finally",
    "for the foreseeable future": "for now",
    "in order to": "to",
    "at the end of the day": "in the end",
    "all in all": "overall",
}

# Filler replacements: map a buzzword to a plainer word (or empty string to
# delete it outright when it is safely removable).
FILLER_REPLACEMENTS = {
    "leverage": "use", "leveraging": "using", "leveraged": "used",
    "utilize": "use", "utilizes": "uses", "utilized": "used", "utilizing": "using",
    "seamless": "smooth", "seamlessly": "smoothly",
    "robust": "solid", "robustly": "dependably", "robustness": "reliability",
    "streamline": "", "streamlined": "", "streamlining": "simplify",
    "optimize": "improve", "optimized": "improved", "optimizing": "improving",
    "innovative": "new", "innovation": "new idea",
    "holistic": "well-rounded",
    "synergy": "teamwork",
    "empower": "help", "empowers": "helps", "empowered": "helped", "empowering": "helpful",
    "facilitate": "help", "facilitates": "helps",
    "pivotal": "important",
    "crucial": "important",
    "vital": "important",
    "essential": "important",
    "imperative": "essential",
    "unlock": "", "unlocks": "", "unlocking": "enable",
    "elevate": "raise", "elevated": "raised",
    "enhance": "improve", "enhances": "improves", "enhanced": "improved",
    "delve": "look",
    "myriad": "many",
    "plethora": "lots",
    "unparalleled": "unmatched",
    "ultimately": "in the end",
    "significantly": "a lot",
    "undoubtedly": "clearly",
    "arguably": "probably",
    "notably": "in particular",
    "comprehensive": "full",
    "actionable": "usable",
    "insightful": "helpful",
    "transformative": "major",
    "cutting-edge": "modern",
    "state-of-the-art": "current",
    "world-class": "excellent",
    "game-changer": "big step",
    "scalable": "flexible",
    "intuitive": "easy to use",
}

CONTRACTION_MAP = [
    ("do not", "don't"), ("does not", "doesn't"),
    ("did not", "didn't"), ("cannot", "can't"), ("can not", "can't"),
    ("will not", "won't"), ("is not", "isn't"), ("are not", "aren't"),
    ("was not", "wasn't"), ("were not", "weren't"),
    ("have not", "haven't"), ("has not", "hasn't"),
    ("would not", "wouldn't"), ("could not", "couldn't"),
    ("should not", "shouldn't"), ("i am", "i'm"),
    ("it is", "it's"), ("it will", "it'll"),
    ("you are", "you're"), ("you will", "you'll"),
    ("we are", "we're"), ("we will", "we'll"),
    ("they are", "they're"), ("they will", "they'll"),
    ("that is", "that's"), ("there is", "there's"),
    ("he is", "he's"), ("she is", "she's"),
]

# Split long sentences on these conjunctions for rhythm variety.
_SPLIT_CONJUNCTIONS = [" and ", " but ", " however, ", " so ", " which ", " because "]


def _fix_sentence_starts(text: str) -> str:
    """Capitalize the first letter after a sentence-ending punctuation."""
    def repl(m):
        return m.group(1) + m.group(2).capitalize()
    return re.sub(r"([.!?]\s+)([a-z])", repl, text)


def _uncapitalize_after_prefix(text: str, prefix: str) -> str:
    """After swapping a leading phrase, lowercase a now-internal word."""
    # If prefix appears mid-sentence, ensure the following word stays lowercase.
    # regex: (?i)(^|\.\s+|\s)prefix\s+([A-Z])
    pattern = re.compile(
        r"(^|(?<=[.!?]\s)|\s)" + re.escape(prefix) + r"\s+([A-Z][a-z]*)",
        flags=re.IGNORECASE,
    )
    return pattern.sub(lambda m: m.group(1) + prefix + " " + m.group(2).lower(), text)


def humanize(text: str, contraction_rate: float = 0.7, seed: int = None) -> str:
    rng = random.Random(seed)
    result = text

    # 1. Swap clichés (longest first to avoid partial/overlapping matches).
    for phrase in sorted(DEFAULT_SWAPS, key=len, reverse=True):
        replacement = DEFAULT_SWAPS[phrase]
        # Guard against duplicate-trailing preposition: if the original ends
        # with "of"/"in"/"on" and the replacement also does, don't double it
        # when followed by the same preposition in the following text.
        result = re.sub(
            re.escape(phrase), lambda m: replacement, result, flags=re.IGNORECASE
        )

    # Clean any accidental "of of", "in in", "to to", "and and" collisions.
    result = re.sub(r"\b(of|in|on|to|for|with|and)\s+(\1)\b", r"\1", result, flags=re.IGNORECASE)

    # 2. Replace / trim filler words for a plainer tone.
    for filler, replacement in sorted(
        FILLER_REPLACEMENTS.items(), key=lambda kv: len(kv[0]), reverse=True
    ):
        pat = re.compile(r"\b" + re.escape(filler) + r"\b", flags=re.IGNORECASE)
        result = pat.sub(replacement, result)
    # Clean up accidental "of of", "in in", "to to" collisions and double spaces.
    result = re.sub(r"\b(of|in|on|to|for|with|and|that)\s+(\1)\b", r"\1", result, flags=re.IGNORECASE)
    result = re.sub(r"\s{2,}", " ", result).strip()
    # Fix awkward leading-space leftovers and repeated spaces around punctuation.
    result = re.sub(r"\s+([,.!?;:])", r"\1", result)

    # 3. Add contractions probabilistically.
    for full, contracted in CONTRACTION_MAP:
        if rng.random() <= contraction_rate:
            result = re.sub(
                r"\b" + re.escape(full) + r"\b",
                contracted,
                result,
                flags=re.IGNORECASE,
            )

    # 4. Split long sentences for rhythm variety.
    pieces = re.split(r"(?<=[.!?])\s+", result)
    new_pieces = []
    for piece in pieces:
        words = piece.split()
        if len(words) >= 18 and rng.random() < 0.5:
            splitter = None
            for conj in _SPLIT_CONJUNCTIONS:
                idx = piece.lower().find(conj)
                if 6 <= idx and (len(words) - len(piece[:idx].split())) >= 4:
                    splitter = (idx, conj)
                    break
            if splitter:
                idx, conj = splitter
                left = piece[:idx].rstrip()
                right = piece[idx:].lstrip()
                # Capitalize the continuation.
                right = right[0].upper() + right[1:]
                piece = left + ". " + right
        new_pieces.append(piece)
    result = " ".join(new_pieces)

    # 5. Fix sentence-start capitalization after any swaps/splits.
    result = _fix_sentence_starts(result)
    # Ensure the very first character of the document is capitalized too.
    if result and result[0].islower():
        result = result[0].upper() + result[1:]

    return result.strip()


def humanize_with_scores(text: str, contraction_rate: float = 0.7, seed: int = None):
    from .detector import detect

    before = detect(text)
    out = humanize(text, contraction_rate=contraction_rate, seed=seed)
    after = detect(out)
    return {
        "result": out,
        "score_before": before.score,
        "score_after": after.score,
    }
