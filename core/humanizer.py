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
    # Long phrases first (longest match wins)
    "it is important to note that": "look,",
    "it is important to note": "look,",
    "it's important to note": "look,",
    "it is worth noting that": "worth saying,",
    "it is worth noting": "worth saying,",
    "it's worth noting": "worth saying,",
    "it should be noted that": "heads up,",
    "it should be noted": "heads up,",
    "it cannot be overstated that": "seriously,",
    "it cannot be overstated": "seriously,",
    "cannot be overstated": "seriously",
    "cannot be understated": "don't overlook",
    "in today's fast-paced world": "these days",
    "in today's digital age": "these days",
    "in today's world": "these days",
    "in this day and age": "nowadays",
    "navigating the landscape of": "working in",
    "navigating the landscape": "working through",
    "navigate the landscape": "work through",
    "navigating the complexities of": "dealing with",
    "a myriad of": "tons of",
    "myriad of": "lots of",
    "a plethora of": "tons of",
    "plethora of": "lots of",
    "unlock the potential of": "make the most of",
    "unlock the potential": "tap into",
    "unlock the power of": "use",
    "unlock the power": "use",
    "harness the power of": "use",
    "harness the power": "use",
    "harness the potential of": "use",
    "harness the potential": "use",
    "tap into the potential of": "use",
    "boasts a": "has a",
    "boasting a": "has a",
    "furthermore": "also",
    "moreover": "also",
    "in conclusion": "so",
    "to sum up": "basically",
    "in summary": "to recap",
    "in essence": "at its core",
    "at the heart of": "in the middle of",
    "plays a crucial role in": "matters for",
    "plays a vital role in": "matters for",
    "plays a pivotal role in": "matters for",
    "plays a crucial role": "really matters",
    "plays a vital role": "really matters",
    "plays a pivotal role": "really matters",
    "crucial role in": "big part of",
    "important role in": "part of",
    "game-changer": "big shift",
    "game changer": "big shift",
    "cutting-edge": "newest",
    "cutting edge": "newest",
    "state-of-the-art": "latest",
    "world-class": "top-tier",
    "best-in-class": "top-notch",
    "revolutionize the way": "change how",
    "revolutionizes the way": "changes how",
    "transform the way": "change how",
    "take your to the next level": "improve your",
    "next level": "new heights",
    "seamless experience": "smooth ride",
    "enhance your": "improve your",
    "elevate your": "boost your",
    "empower you to": "help you",
    "empower you": "help you",
    "in the realm of": "in the world of",
    "when it comes to": "for",
    "it goes without saying that": "obviously",
    "it goes without saying": "obviously",
    "needless to say": "clearly",
    "on the other hand": "but",
    "in addition": "plus",
    "additionally": "plus",
    "more importantly": "better yet",
    "most importantly": "most of all",
    "in other words": "basically",
    "it is essential to": "you need to",
    "it is crucial to": "you really need to",
    "it is imperative": "you have to",
    "be that as it may": "even so",
    "a wide range of": "all sorts of",
    "a broad range of": "all sorts of",
    "a variety of": "several",
    "an array of": "a bunch of",
    "delve into": "dig into",
    "delving into": "digging into",
    "delve": "dig",
    "ever-evolving": "always-changing",
    "ever changing": "always changing",
    "dynamic landscape": "shifting field",
    "the power of technology": "what tech can do",
    "unparalleled": "one-of-a-kind",
    "seamlessly": "smoothly",
    "streamline your": "simplify your",
    "first and foremost": "first off",
    "last but not least": "and finally",
    "for the foreseeable future": "for now",
    "in order to": "to",
    "at the end of the day": "when all is said and done",
    "all in all": "overall",
    "in an increasingly": "in an ever-more",
    "taking into consideration": "keeping in mind",
    "the fact that": "the reality that",
    "well-architected": "well-built",
    "industry-leading": "top-rated",
    "mission-critical": "essential",
    "best practices": "proven approaches",
    "to ensure": "to make sure",
    "in the fast-paced": "in the quick-moving",
    "another key": "another big",
    "the key to": "the trick to",
    "a key aspect": "a big part",
    "remarkable": "impressive",
    "intuitive": "easy to pick up",
    "user-friendly": "easy to use",
    "ultimately": "in the end",
    "overall": "all things considered",
    "consequently": "so",
    "therefore": "so",
    "thus": "so",
    "as a result": "because of that",
    "by and large": "mostly",
    "in the grand scheme of things": "looking at the bigger picture",
    "the landscape of": "the world of",
    "landscape of": "world of",
}

# Sentence-level transformations: full patterns that restructure AI prose
SENTENCE_SWAPS = [
    # Break up "It is X that Y" constructions
    (r"[Ii]t is (?:important|crucial|essential|vital|imperative) (?:to|that)", "you need to"),
    (r"[Ii]t (?:should|must|ought to) be (?:noted|remembered|understood) that", "remember:"),
    # Passive voice -> active
    (r"are (?:being|currently) (\w+ed)", r"are \1"),
    (r"is (?:being|currently) (\w+ed)", r"is \1"),
    # Wordy constructions
    (r"due to the fact that", "because"),
    (r"in spite of the fact that", "even though"),
    (r"despite the fact that", "even though"),
    (r"for the purpose of", "to"),
    (r"with regard to", "about"),
    (r"in relation to", "about"),
    (r"at this point in time", "now"),
    (r"in the near future", "soon"),
    (r"on a daily basis", "every day"),
    (r"at the present time", "right now"),
    (r"in the event that", "if"),
    (r"under circumstances in which", "when"),
    (r"it is (?:clear|obvious|evident) that", "clearly,"),
    (r"there is no doubt that", "no doubt"),
    (r"it (?:can|should|must) be (?:seen|noted|observed) that", ""),
    (r"it (?:has|have) been (?:observed|noted|established) that", ""),
    (r"research (?:has shown|indicates|suggests) that", "studies show"),
    (r"studies have (?:shown|demonstrated|found) that", "research shows"),
    (r"it is (?:widely|commonly|generally) (?:accepted|acknowledged|believed) that", "most people agree"),
    (r"a (?:significant|substantial|considerable) (?:number|amount|percentage) of", "many"),
    (r"a (?:large|great) (?:number|amount) of", "lots of"),
    (r"in a (?:significant|substantial|manner)", "greatly"),
    (r"to a (?:significant|substantial) (?:degree|extent)", "a lot"),
    (r"plays an? (?:important|crucial|vital|significant|key) role in", "matters for"),
    (r"has an? (?:important|crucial|vital|significant) impact on", "affects"),
    (r"has a (?:significant|substantial|major) impact on", "greatly affects"),
    (r"is (?:capable of|able to)", "can"),
    (r"has the ability to", "can"),
    (r"is (?:able to|capable of)", "can"),
    (r"in terms of", "for"),
    (r"with respect to", "about"),
    (r"prior to", "before"),
    (r"subsequent to", "after"),
    (r"in the absence of", "without"),
    (r"by means of", "via"),
    (r"in the process of", ""),
    (r"the majority of", "most"),
    (r"a (?:sufficient|adequate) (?:amount|quantity) of", "enough"),
    (r"conduct (?:an? )?(?:research|study|analysis)", "do research"),
    (r"perform (?:an? )?(?:analysis|study|test)", "run"),
    (r"make (?:an? )?(?:decision|choice|determination)", "decide"),
    (r"give (?:consideration|thought) to", "consider"),
    (r"take into (?:consideration|account)", "consider"),
    (r"come to (?:the conclusion|a conclusion)", "conclude"),
    (r"reach (?:an? )?(?:conclusion|agreement|decision)", "conclude"),
    (r"in (?:conclusion|summary|closing)", "to wrap up"),
    (r"it (?:could|might|may) be (?:argued|said|stated) that", "you could say"),
    (r"it (?:is|was) (?:widely|commonly) (?:believed|thought|assumed) that", "people often say"),
    (r"from (?:a|an) (?:historical|practical|theoretical) (?:perspective|standpoint|point of view)", "looking at it"),
    (r"it (?:should|must) be (?:noted|mentioned|pointed out) that", "note that"),
    (r"as (?:previously|earlier) (?:mentioned|stated|noted)", "like I said"),
    (r"in (?:other words|essence|summary)", "basically"),
    (r"to put it (?:simply|another way)", "simply put"),
    (r"that being said", "that said"),
    (r"with that in mind", "keeping that in mind"),
    (r"having said that", "but still"),
    (r"in (?:fact|reality|practice)", "actually"),
    (r"it (?:is|was) (?:worth|important) (?:noting|mentioning|remembering) that", "note that"),
]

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
    "imperative": "must",
    "unlock": "", "unlocks": "", "unlocking": "enable",
    "elevate": "raise", "elevated": "raised",
    "enhance": "improve", "enhances": "improves", "enhanced": "improved",
    "delve": "dig",
    "myriad": "many",
    "plethora": "tons",
    "unparalleled": "unique",
    "ultimately": "in the end",
    "significantly": "a lot",
    "undoubtedly": "clearly",
    "arguably": "probably",
    "notably": "especially",
    "comprehensive": "full",
    "actionable": "usable",
    "insightful": "helpful",
    "transformative": "huge",
    "cutting-edge": "newest",
    "state-of-the-art": "latest",
    "world-class": "top-tier",
    "game-changer": "big shift",
    "scalable": "flexible",
    "intuitive": "easy to use",
    "paradigm": "model",
    "paradigms": "models",
    "ecosystem": "network",
    "ecosystems": "networks",
    "disruptive": "groundbreaking",
    "disrupt": "shake up",
    "modernize": "update",
    "modernizing": "updating",
    "multifaceted": "complex",
    "multidimensional": "complex",
    "next-generation": "new",
    "next generation": "new",
    "transformative": "huge",
    "transformational": "huge",
    "fundamentally": "at its core",
    "substantially": "a lot",
    "drastically": "dramatically",
    "overwhelmingly": "mostly",
    "incredibly": "really",
    "extremely": "very",
    "undeniably": "clearly",
    "insights": "ideas",
    "optimization": "improvement",
    "robustness": "strength",
    "scalability": "flexibility",
    "utilisation": "use",
    "utilization": "use",
    "optimise": "improve",
    "innoviatively": "smartly",
    "holistically": "thoroughly",
    "synergies": "teamwork",
    "synergize": "work together",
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

    # 1. Apply sentence-level regex transformations (wordy -> plain).
    for pattern, replacement in SENTENCE_SWAPS:
        try:
            result = re.sub(pattern, replacement, result, flags=re.IGNORECASE)
        except re.error:
            pass

    # 2. Swap clichés (longest first to avoid partial/overlapping matches).
    for phrase in sorted(DEFAULT_SWAPS, key=len, reverse=True):
        replacement = DEFAULT_SWAPS[phrase]
        result = re.sub(
            re.escape(phrase), lambda m: replacement, result, flags=re.IGNORECASE
        )

    # Clean any accidental "of of", "in in", "to to", "and and" collisions.
    result = re.sub(r"\b(of|in|on|to|for|with|and)\s+(\1)\b", r"\1", result, flags=re.IGNORECASE)

    # 3. Replace / trim filler words for a plainer tone.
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

    # 4. Add contractions probabilistically.
    for full, contracted in CONTRACTION_MAP:
        if rng.random() <= contraction_rate:
            result = re.sub(
                r"\b" + re.escape(full) + r"\b",
                contracted,
                result,
                flags=re.IGNORECASE,
            )

    # 5. Split long sentences for rhythm variety.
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

    # 6. Fix sentence-start capitalization after any swaps/splits.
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
