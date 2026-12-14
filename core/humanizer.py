"""Production-grade humanizer - transforms AI text to natural human prose.

Aggressive rewriting with:
- Sentence restructuring and reordering
- Vocabulary substitution with synonyms
- Adding human speech patterns (hedging, personal touches)
- Breaking uniform structure
- Adding rhetorical questions
- Varying sentence openings dramatically
- Colloquial transitions
- Personality injection
"""

import random
import re

from . import signatures


# --- Phrase swaps (longest first) ---
DEFAULT_SWAPS = {
    # Long phrases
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
    "in conclusion": "to wrap up",
    "to sum up": "basically",
    "in summary": "to recap",
    "to conclude": "so",
    "concluding": "so",
    "in the conclude": "to wrap up",
    "in concluding": "to wrap up",
    "in the conclusion": "to wrap up",
    "the conclusion": "the wrap-up",
    "conclusion": "wrap-up",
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


# --- Sentence-level regex transformations ---
SENTENCE_SWAPS = [
    (r"[Ii]t is (?:important|crucial|essential|vital|imperative) (?:to|that)", "you need to"),
    (r"[Ii]t (?:should|must|ought to) be (?:noted|remembered|understood) that", "remember:"),
    (r"are (?:being|currently) (\w+ed)", r"are \1"),
    (r"is (?:being|currently) (\w+ed)", r"is \1"),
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
    (r"it is (?:clear|obvious|evident) that", "clearly,"),
    (r"there is no doubt that", "no doubt"),
    (r"it (?:can|should|must) be (?:seen|noted|observed) that", ""),
    (r"it (?:has|have) been (?:observed|noted|established) that", ""),
    (r"research (?:has shown|indicates|suggests) that", "studies show"),
    (r"studies have (?:shown|demonstrated|found) that", "research shows"),
    (r"it is (?:widely|commonly|generally) (?:accepted|acknowledged|believed) that", "most people agree"),
    (r"a (?:significant|substantial|considerable) (?:number|amount|percentage) of", "many"),
    (r"a (?:large|great) (?:number|amount) of", "lots of"),
    (r"plays an? (?:important|crucial|vital|significant|key) role in", "matters for"),
    (r"has an? (?:important|crucial|vital|significant) impact on", "affects"),
    (r"has a (?:significant|substantial|major) impact on", "greatly affects"),
    (r"is (?:capable of|able to)", "can"),
    (r"has the ability to", "can"),
    (r"in terms of", "for"),
    (r"with respect to", "about"),
    (r"prior to", "before"),
    (r"subsequent to", "after"),
    (r"in the absence of", "without"),
    (r"by means of", "via"),
    (r"the majority of", "most"),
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


# --- Filler word replacements ---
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
    "holistically": "thoroughly",
    "synergies": "teamwork",
    "synergize": "work together",
}


# --- Contraction map ---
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
    ("let us", "let's"), ("we have", "we've"),
    ("you have", "you've"), ("they have", "they've"),
    ("i have", "i've"), ("i will", "i'll"),
    ("who is", "who's"), ("what is", "what's"),
    ("here is", "here's"), ("there are", "there're"),
]


# --- Human speech patterns to inject ---
HUMAN_OPENERS = [
    "Look,", "Honestly,", "Here's the thing:", "So basically,",
    "The way I see it,", "To be fair,", "In practice,",
    "Real talk:", "Straight up,", "No kidding,",
    "Thing is,", "Here's what I mean:", "Picture this:",
]

HUMAN_HEDGES = [
    "I think", "I'd say", "Probably", "Maybe", "Seems like",
    "From what I can tell", "As far as I can tell", "I'm pretty sure",
    "If I had to guess", "My take is",
]

HUMAN_TRANSITIONS = [
    "But here's the catch:", "That said,", "On flip side,",
    "Then again,", "Having said that,", "Still,",
    "Plus,", "Also,", "And honestly,",
    "The thing is,", "What's interesting is",
]

HUMAN_ENDINGS = [
    "At least that's how I see it.", "But hey, that's just me.",
    "Or so the story goes.", "Take it or leave it.",
    "That's my two cents.", "Anyway, you get the idea.",
]

# --- Sentence starters for variety ---
SENTENCE_STARTERS = [
    "The truth is,", "Here's the deal:", "Simply put,",
    "In plain English,", "To put it bluntly,", "Bottom line:",
    "Long story short,", "Cutting to the chase,",
    "If I'm being honest,", "Between you and me,",
]

# --- Words that can be replaced with synonyms for variety ---
SYNONYMS = {
    "important": ["key", "big", "significant", "notable", "critical"],
    "good": ["solid", "decent", "solid", "reliable", "proven"],
    "bad": ["poor", "weak", "problematic", "shaky", "dodgy"],
    "big": ["large", "major", "substantial", "considerable", "huge"],
    "small": ["little", "minor", "slight", "modest", "tiny"],
    "use": ["employ", "apply", "work with", "go with", "lean on"],
    "make": ["build", "create", "put together", "craft", "produce"],
    "show": ["demonstrate", "prove", "reveal", "indicate", "suggest"],
    "help": ["assist", "aid", "support", "back up", "lend a hand"],
    "start": ["begin", "kick off", "get going", "launch", "initiate"],
    "end": ["finish", "wrap up", "close out", "conclude", "complete"],
    "change": ["shift", "alter", "adjust", "modify", "tweak"],
    "problem": ["issue", "challenge", "hurdle", "snag", "obstacle"],
    "solution": ["fix", "answer", "workaround", "remedy", "approach"],
    "way": ["method", "approach", "strategy", "technique", "angle"],
    "thing": ["element", "factor", "aspect", "piece", "part"],
    "very": ["really", "super", "incredibly", "extremely", "pretty"],
    "many": ["lots of", "plenty of", "a ton of", "countless", "numerous"],
    "new": ["fresh", "recent", "latest", "novel", "brand-new"],
    "work": ["function", "operate", "perform", "run", "act"],
    "need": ["require", "want", "must have", "gotta have"],
    "want": ["need", "desire", "crave", "aim for", "go for"],
    "think": ["believe", "reckon", "figure", "suppose", "guess"],
    "say": ["mention", "state", "point out", "note", "remark"],
    "give": ["provide", "offer", "supply", "hand over", "deliver"],
    "find": ["discover", "locate", "uncover", "come across", "spot"],
    "keep": ["hold onto", "retain", "maintain", "preserve", "stick with"],
    "try": ["attempt", "give it a shot", "have a go", "make an effort"],
    "look": ["seem", "appear", "come across as", "strike me as"],
}


def _fix_sentence_starts(text: str) -> str:
    """Capitalize the first letter after a sentence-ending punctuation."""
    def repl(m):
        return m.group(1) + m.group(2).capitalize()
    return re.sub(r"([.!?]\s+)([a-z])", repl, text)


def _split_long_sentences(text: str, rng: random.Random, rate: float = 0.6) -> str:
    """Split long sentences for rhythm variety."""
    pieces = re.split(r"(?<=[.!?])\s+", text)
    new_pieces = []
    conjunctions = [" and ", " but ", " however, ", " so ", " which ", " because ", " while ", " although "]

    for piece in pieces:
        words = piece.split()
        if len(words) >= 15 and rng.random() < rate:
            splitter = None
            for conj in conjunctions:
                idx = piece.lower().find(conj)
                if 5 <= idx and (len(words) - len(piece[:idx].split())) >= 3:
                    splitter = (idx, conj)
                    break
            if splitter:
                idx, conj = splitter
                left = piece[:idx].rstrip()
                right = piece[idx:].lstrip()
                if right:
                    right = right[0].upper() + right[1:]
                    piece = left + ". " + right
        new_pieces.append(piece)
    return " ".join(new_pieces)


def _vary_sentence_openings(text: str, rng: random.Random) -> str:
    """Add varied sentence openings to break uniformity."""
    sentences = re.split(r"(?<=[.!?])\s+", text)
    new_sentences = []

    for i, sent in enumerate(sentences):
        # Randomly add a human opener to some sentences
        if rng.random() < 0.25 and i > 0 and len(sent.split()) > 4:
            opener = rng.choice(HUMAN_OPENERS + SENTENCE_STARTERS)
            # Don't double up on already-present openers
            if not any(sent.lower().startswith(o.lower()[:10]) for o in HUMAN_OPENERS + SENTENCE_STARTERS):
                sent = opener + " " + sent[0].lower() + sent[1:] if sent else sent
        new_sentences.append(sent)

    return " ".join(new_sentences)


def _add_hedges(text: str, rng: random.Random) -> str:
    """Add hedging language humans use."""
    if rng.random() < 0.4:
        # Add hedge to a random sentence
        sentences = re.split(r"(?<=[.!?])\s+", text)
        if len(sentences) > 2:
            idx = rng.randint(1, len(sentences) - 1)
            hedge = rng.choice(HUMAN_HEDGES)
            if not any(h in sentences[idx] for h in HUMAN_HEDGES):
                sentences[idx] = hedge + " " + sentences[idx][0].lower() + sentences[idx][1:]
            text = " ".join(sentences)
    return text


def _add_transitions(text: str, rng: random.Random) -> str:
    """Add human-style transitions between ideas."""
    sentences = re.split(r"(?<=[.!?])\s+", text)
    if len(sentences) < 3:
        return text

    new_sentences = [sentences[0]]
    for i in range(1, len(sentences)):
        # Occasionally add a transition (but not if one is already present)
        if rng.random() < 0.18:
            transition = rng.choice(HUMAN_TRANSITIONS)
            # Check if sentence already starts with a transition or opener
            starts_with_transition = any(
                sentences[i].lower().startswith(t.lower()[:8])
                for t in HUMAN_TRANSITIONS + HUMAN_OPENERS + SENTENCE_STARTERS
            )
            if not starts_with_transition:
                sentences[i] = transition + " " + sentences[i][0].lower() + sentences[i][1:]
        new_sentences.append(sentences[i])

    return " ".join(new_sentences)


def _replace_with_synonyms(text: str, rng: random.Random) -> str:
    """Replace common words with synonyms for vocabulary variety."""
    for word, synonyms in SYNONYMS.items():
        if rng.random() < 0.3:  # 30% chance to replace each word
            pattern = re.compile(r"\b" + re.escape(word) + r"\b", flags=re.IGNORECASE)
            if pattern.search(text):
                replacement = rng.choice(synonyms)
                text = pattern.sub(replacement, text, count=1)
    return text


def _inject_personality(text: str, rng: random.Random) -> str:
    """Add personal touches and personality."""
    # Occasionally add a rhetorical question
    if rng.random() < 0.15:
        sentences = text.split(". ")
        if len(sentences) > 1:
            insert_pos = rng.randint(1, len(sentences) - 1)
            questions = [
                "Makes sense, right?",
                "See what I mean?",
                "Sound familiar?",
                "You know what I mean?",
                "Am I right?",
            ]
            q = rng.choice(questions)
            sentences.insert(insert_pos, q)
            text = ". ".join(sentences)

    # Occasionally add an ending comment
    if rng.random() < 0.2 and not text.rstrip().endswith("?"):
        ending = rng.choice(HUMAN_ENDINGS)
        text = text.rstrip() + " " + ending

    return text


def _break_uniform_paragraphs(text: str, rng: random.Random) -> str:
    """Break uniform paragraph structure."""
    paragraphs = text.split("\n\n")
    if len(paragraphs) < 2:
        return text

    # Occasionally merge or split paragraphs
    new_paragraphs = []
    i = 0
    while i < len(paragraphs):
        if rng.random() < 0.2 and i + 1 < len(paragraphs):
            # Merge two paragraphs
            merged = paragraphs[i] + " " + paragraphs[i + 1]
            new_paragraphs.append(merged)
            i += 2
        else:
            new_paragraphs.append(paragraphs[i])
            i += 1

    return "\n\n".join(new_paragraphs)


def humanize(text: str, contraction_rate: float = 0.8, seed: int = None) -> str:
    """Transform AI text into natural human prose.

    Args:
        text: Input text to humanize
        contraction_rate: Probability of adding contractions (0.0-1.0)
        seed: Random seed for reproducible output

    Returns:
        Humanized text
    """
    if not text or not text.strip():
        return ""

    rng = random.Random(seed)
    result = text

    # 1. Apply sentence-level regex transformations
    for pattern, replacement in SENTENCE_SWAPS:
        try:
            result = re.sub(pattern, replacement, result, flags=re.IGNORECASE)
        except re.error:
            pass

    # 2. Swap clichés (longest first)
    for phrase in sorted(DEFAULT_SWAPS, key=len, reverse=True):
        replacement = DEFAULT_SWAPS[phrase]
        result = re.sub(
            re.escape(phrase), lambda m: replacement, result, flags=re.IGNORECASE
        )

    # Clean duplicate prepositions
    result = re.sub(r"\b(of|in|on|to|for|with|and)\s+(\1)\b", r"\1", result, flags=re.IGNORECASE)

    # 3. Replace filler words
    for filler, replacement in sorted(
        FILLER_REPLACEMENTS.items(), key=lambda kv: len(kv[0]), reverse=True
    ):
        pat = re.compile(r"\b" + re.escape(filler) + r"\b", flags=re.IGNORECASE)
        result = pat.sub(replacement, result)

    # Clean up duplicates and spaces
    result = re.sub(r"\b(of|in|on|to|for|with|and|that)\s+(\1)\b", r"\1", result, flags=re.IGNORECASE)
    result = re.sub(r"\s{2,}", " ", result).strip()
    result = re.sub(r"\s+([,.!?;:])", r"\1", result)

    # 4. Add contractions
    for full, contracted in CONTRACTION_MAP:
        if rng.random() <= contraction_rate:
            result = re.sub(
                r"\b" + re.escape(full) + r"\b",
                contracted,
                result,
                flags=re.IGNORECASE,
            )

    # 5. Split long sentences
    result = _split_long_sentences(result, rng, rate=0.55)

    # 6. Vary sentence openings
    result = _vary_sentence_openings(result, rng)

    # 7. Add hedging
    result = _add_hedges(result, rng)

    # 8. Add transitions
    result = _add_transitions(result, rng)

    # 9. Replace with synonyms for variety
    result = _replace_with_synonyms(result, rng)

    # 10. Inject personality
    result = _inject_personality(result, rng)

    # 11. Fix sentence-start capitalization
    result = _fix_sentence_starts(result)

    # 12. Final cleanup - fix any remaining awkward phrasing
    result = re.sub(r"\bin the conclude\b", "to wrap up", result, flags=re.IGNORECASE)
    result = re.sub(r"\bin conclude\b", "to wrap up", result, flags=re.IGNORECASE)
    result = re.sub(r"\bthe conclude\b", "the wrap-up", result, flags=re.IGNORECASE)
    result = re.sub(r"\s{2,}", " ", result).strip()

    # Ensure first character is capitalized
    if result and result[0].islower():
        result = result[0].upper() + result[1:]

    return result.strip()


def humanize_with_scores(text: str, contraction_rate: float = 0.8, seed: int = None):
    """Humanize text and return before/after detection scores."""
    from .detector import detect

    before = detect(text)
    out = humanize(text, contraction_rate=contraction_rate, seed=seed)
    after = detect(out)
    return {
        "result": out,
        "score_before": before.score,
        "score_after": after.score,
        "improvement": round(before.score - after.score, 1),
        "verdict_before": before.verdict,
        "verdict_after": after.verdict,
        "ai_model_before": before.ai_model_guess,
        "checked_with": before.checked_with,
    }
