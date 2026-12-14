"""Advanced statistical analysis for AI detection.

Implements production-grade signals without ML models:
- Burstiness (sentence length variation - humans vary more)
- Vocabulary richness (type-token ratio, hapax legomena)
- N-gram repetition (AI repeats phrases)
- Function word distribution
- Punctuation fingerprinting
- Syntactic complexity variation
- Paragraph structure analysis
- Repetition entropy
- Readability metrics
- Information density
"""

import math
import re
import statistics
from collections import Counter
from dataclasses import dataclass


# --- Function words (high frequency, low content - distribution differs) ---
FUNCTION_WORDS = {
    "the", "a", "an", "and", "or", "but", "in", "on", "at", "to", "for",
    "of", "with", "by", "from", "as", "into", "through", "during", "before",
    "after", "above", "below", "between", "out", "off", "over", "under",
    "again", "further", "then", "once", "here", "there", "when", "where",
    "why", "how", "all", "both", "each", "few", "more", "most", "other",
    "some", "such", "no", "nor", "not", "only", "own", "same", "so", "than",
    "too", "very", "can", "will", "just", "don", "should", "now", "is",
    "are", "was", "were", "be", "been", "being", "have", "has", "had",
    "do", "does", "did", "would", "could", "may", "might", "must", "shall",
    "this", "that", "these", "those", "i", "you", "he", "she", "it", "we",
    "they", "me", "him", "her", "us", "them", "my", "your", "his", "its",
    "our", "their", "what", "which", "who", "whom",
}

# Content words tend to be longer, more specific
CONTENT_POS = re.compile(
    r"\b(?:ation|ment|ness|ity|ence|ance|ism|ist|ology|graphy|onomy)\b",
    re.IGNORECASE,
)

# --- Common human speech patterns ---
HUMAN_MARKERS = {
    "contractions": re.compile(
        r"\b(?:don't|doesn't|didn't|isn't|aren't|wasn't|weren't|haven't|hasn't|"
        r"hadn't|wouldn't|couldn't|shouldn't|can't|won't|i'm|i've|i'll|i'd|"
        r"you're|you've|you'll|we're|we've|we'll|they're|they've|they'll|"
        r"that's|it's|he's|she's|let's|there's|here's|what's|who's)\b",
        re.IGNORECASE,
    ),
    "informal": re.compile(
        r"\b(?:yeah|yep|nope|okay|ok|gotcha|wow|omg|lol|btw|imo|imho|"
        r"kinda|sorta|gonna|wanna|gotta|dunno|ain't|y'all|folks|guys)\b",
        re.IGNORECASE,
    ),
    "hedging": re.compile(
        r"\b(?:maybe|perhaps|probably|possibly|arguably|somewhat|rather|"
        r"fairly|quite|pretty|sort of|kind of|i guess|i think|i suppose|"
        r"it seems|it appears|apparently|presumably)\b",
        re.IGNORECASE,
    ),
    "personal": re.compile(
        r"\b(?:i|me|my|myself|we|us|our|ours|you|your|yours)\b",
        re.IGNORECASE,
    ),
    "questions": re.compile(r"\?"),
    "exclamations": re.compile(r"!"),
}

# --- AI writing patterns ---
AI_MARKERS = {
    "formal_transitions": re.compile(
        r"\b(?:furthermore|moreover|consequently|thus|hence|therefore|"
        r"additionally|nevertheless|nonetheless|accordingly|whereas|"
        r"hereby|thereby|herein|therein|wherein)\b",
        re.IGNORECASE,
    ),
    "academic_hedges": re.compile(
        r"\b(?:it is (?:important|worth|notable|interesting) to (?:note|mention|"
        r"observe|consider|emphasize)|research (?:suggests|indicates|demonstrates|"
        r"shows|reveals)|studies (?:have )?(?:shown|demonstrated|found|revealed)|"
        r"it (?:has|have) been (?:shown|demonstrated|established|proven))\b",
        re.IGNORECASE,
    ),
    "stock_phrases": re.compile(
        r"\b(?:in today's (?:fast-paced|digital|modern|competitive) world|"
        r"plays a (?:crucial|vital|pivotal|significant|key) role|"
        r"the landscape of|navigating the|a myriad of|a plethora of|"
        r"cutting-edge|state-of-the-art|game-changer|game changer|"
        r"harness the power|unlock the potential|delve into)\b",
        re.IGNORECASE,
    ),
    "passive_voice": re.compile(
        r"\b(?:is|are|was|were|be|been|being)\s+\w+(?:ed|en|t)\b",
        re.IGNORECASE,
    ),
    "nominalizations": re.compile(
        r"\b(?:implementation|utilization|optimization|integration|"
        r"facilitation|demonstration|identification|evaluation|"
        r"establishment|development|improvement|enhancement)\b",
        re.IGNORECASE,
    ),
    "vague_generics": re.compile(
        r"\b(?:various|numerous|multiple|several|diverse|wide range|"
        r"broad spectrum|vast array|significant number|considerable amount|"
        r"substantial portion|considerable amount)\b",
        re.IGNORECASE,
    ),
}


@dataclass
class StatisticalSignals:
    """Computed statistical signals for detection."""
    burstiness: float  # 0-100, higher = more human-like variation
    vocab_richness: float  # 0-100, type-token ratio
    hapax_ratio: float  # 0-100, unique words ratio
    ngram_repetition: float  # 0-100, higher = more AI-like repetition
    function_word_score: float  # 0-100, distribution match
    punctuation_entropy: float  # 0-100, higher = more varied = human
    syntactic_variation: float  # 0-100, sentence structure variety
    paragraph_uniformity: float  # 0-100, higher = more AI-like
    readability_score: float  # 0-100, Flesch-like
    information_density: float  # 0-100, content word ratio
    human_marker_score: float  # 0-100, human writing markers
    ai_marker_score: float  # 0-100, AI writing markers
    repetition_entropy: float  # 0-100, word repetition patterns
    sentence_opening_variety: float  # 0-100, varied openings = human


def _words(text: str) -> list[str]:
    return re.findall(r"[a-z']+", text.lower())


def _sentences(text: str) -> list[str]:
    parts = re.split(r"(?<=[.!?])\s+", text.strip())
    return [p.strip() for p in parts if len(p.split()) >= 2]


def _paragraphs(text: str) -> list[str]:
    parts = re.split(r"\n\s*\n", text.strip())
    return [p.strip() for p in parts if p.strip()]


def compute_burstiness(sentences: list[str]) -> float:
    """Measure sentence length variation. Humans vary more (higher = human)."""
    if len(sentences) < 3:
        return 50.0

    lengths = [len(s.split()) for s in sentences]
    mean_len = statistics.mean(lengths)
    if mean_len == 0:
        return 50.0

    stdev = statistics.stdev(lengths) if len(lengths) > 1 else 0
    cv = stdev / mean_len  # coefficient of variation

    # Humans typically: CV > 0.4, AI: CV < 0.3
    # Map: 0.0 -> 0, 0.5 -> 100, cap at 100
    return min(100.0, cv * 200)


def compute_vocab_richness(words: list[str]) -> float:
    """Type-token ratio. Higher = more diverse vocabulary = human."""
    if not words:
        return 0.0

    unique = set(words)
    ttr = len(unique) / len(words)

    # Normalize: typical human TTR ~0.6-0.8, AI ~0.4-0.6
    # Map 0.3 -> 0, 0.8 -> 100
    return max(0.0, min(100.0, (ttr - 0.3) / 0.5 * 100))


def compute_hapax_ratio(words: list[str]) -> float:
    """Ratio of words that appear only once. Higher = human."""
    if not words:
        return 0.0

    counts = Counter(words)
    hapax = sum(1 for c in counts.values() if c == 1)
    ratio = hapax / len(counts)

    # Humans: ~0.7-0.9, AI: ~0.5-0.7
    return max(0.0, min(100.0, (ratio - 0.4) / 0.5 * 100))


def compute_ngram_repetition(text: str, n: int = 3) -> float:
    """Measure n-gram repetition. AI repeats phrases more."""
    words = _words(text)
    if len(words) < n + 2:
        return 0.0

    ngrams = [tuple(words[i:i+n]) for i in range(len(words) - n + 1)]
    if not ngrams:
        return 0.0

    counts = Counter(ngrams)
    repeated = sum(c - 1 for c in counts.values() if c > 1)
    repetition_rate = repeated / len(ngrams)

    # AI: higher repetition. Map 0 -> 0, 0.15 -> 100
    return min(100.0, repetition_rate / 0.15 * 100)


def compute_function_word_score(words: list[str]) -> float:
    """Analyze function word distribution. AI has different patterns."""
    if not words:
        return 50.0

    func_count = sum(1 for w in words if w in FUNCTION_WORDS)
    ratio = func_count / len(words)

    # Human English: ~40-55% function words
    # AI tends to be slightly different
    if 0.40 <= ratio <= 0.55:
        return 80.0  # Good match for human
    elif 0.35 <= ratio < 0.40 or 0.55 < ratio <= 0.60:
        return 60.0
    else:
        return 30.0


def compute_punctuation_entropy(text: str) -> float:
    """Measure punctuation variety. Humans use more varied punctuation."""
    punct_chars = re.findall(r"[,.;:!?—\-\"'()\[\]{}]", text)
    if not punct_chars:
        return 0.0

    counts = Counter(punct_chars)
    total = len(punct_chars)

    # Shannon entropy
    entropy = -sum((c/total) * math.log2(c/total) for c in counts.values())

    # Max entropy for ~10 common punctuation marks ~3.3
    max_entropy = 3.3
    normalized = min(100.0, (entropy / max_entropy) * 100)

    return normalized


def compute_syntactic_variation(sentences: list[str]) -> float:
    """Measure variation in sentence structures."""
    if len(sentences) < 3:
        return 50.0

    # Analyze sentence beginnings (first 2 words)
    openers = []
    for s in sentences:
        w = s.split()[:2]
        if w:
            openers.append(" ".join(w).lower())

    opener_counts = Counter(openers)
    unique_openers = len(opener_counts)
    total = len(openers)

    # More unique openers = more varied = human
    variety_ratio = unique_openers / total

    # Also check if sentences start with different parts of speech patterns
    # Simple heuristic: different starting words = more variety
    unique_starting_words = len(set(o.split()[0] for o in openers if o))
    word_variety = unique_starting_words / total if total > 0 else 0

    combined = (variety_ratio * 0.6 + word_variety * 0.4) * 100
    return min(100.0, combined)


def compute_paragraph_uniformity(paragraphs: list[str]) -> float:
    """Measure paragraph length uniformity. AI tends to be uniform."""
    if len(paragraphs) < 2:
        return 50.0

    lengths = [len(p.split()) for p in paragraphs]
    mean_len = statistics.mean(lengths)
    if mean_len == 0:
        return 50.0

    stdev = statistics.stdev(lengths) if len(lengths) > 1 else 0
    cv = stdev / mean_len

    # AI: low CV (uniform). Humans: higher CV (varied)
    # Map: 0 -> 100 (uniform=AI), 0.6 -> 0 (varied=human)
    return max(0.0, min(100.0, (1 - cv / 0.6) * 100))


def compute_readability(text: str, words: list[str], sentences: list[str]) -> float:
    """Flesch Reading Ease approximation."""
    if not words or not sentences:
        return 50.0

    word_count = len(words)
    sentence_count = len(sentences)

    # Syllable estimation
    def count_syllables(word):
        word = word.lower()
        count = 0
        vowels = "aeiouy"
        prev_vowel = False
        for char in word:
            is_vowel = char in vowels
            if is_vowel and not prev_vowel:
                count += 1
            prev_vowel = is_vowel
        if word.endswith("e") and count > 1:
            count -= 1
        return max(1, count)

    syllable_count = sum(count_syllables(w) for w in words)

    # Flesch Reading Ease
    # 206.835 - 1.015 * (words/sentences) - 84.6 * (syllables/words)
    asl = word_count / sentence_count  # average sentence length
    asw = syllable_count / word_count  # average syllables per word

    fre = 206.835 - 1.015 * asl - 84.6 * asw

    # Map to 0-100 (Flesch is typically 0-100)
    return max(0.0, min(100.0, fre))


def compute_information_density(words: list[str]) -> float:
    """Ratio of content words to total words."""
    if not words:
        return 0.0

    # Content words: not in FUNCTION_WORDS, typically longer
    content_count = 0
    for w in words:
        if w not in FUNCTION_WORDS:
            content_count += 1
        elif CONTENT_POS.search(w):
            content_count += 1

    ratio = content_count / len(words)

    # Typical: 0.45-0.65
    # Map 0.3 -> 0, 0.7 -> 100
    return max(0.0, min(100.0, (ratio - 0.3) / 0.4 * 100))


def compute_human_markers(text: str) -> float:
    """Score based on human writing markers."""
    score = 0.0
    text_lower = text.lower()

    # Contractions (strong human indicator)
    contractions = len(HUMAN_MARKERS["contractions"].findall(text))
    score += min(30.0, contractions * 5)

    # Informal language
    informal = len(HUMAN_MARKERS["informal"].findall(text))
    score += min(20.0, informal * 8)

    # Hedging (humans hedge more)
    hedging = len(HUMAN_MARKERS["hedging"].findall(text))
    score += min(20.0, hedging * 5)

    # Questions (humans ask more)
    questions = len(HUMAN_MARKERS["questions"].findall(text))
    score += min(15.0, questions * 7)

    # Personal pronouns
    personal = len(HUMAN_MARKERS["personal"].findall(text_lower))
    word_count = len(text_lower.split())
    if word_count > 0:
        personal_ratio = personal / word_count
        score += min(15.0, personal_ratio * 100)

    return min(100.0, score)


def compute_ai_markers(text: str) -> float:
    """Score based on AI writing markers."""
    score = 0.0

    # Formal transitions
    formal = len(AI_MARKERS["formal_transitions"].findall(text))
    score += min(25.0, formal * 6)

    # Academic hedges
    academic = len(AI_MARKERS["academic_hedges"].findall(text))
    score += min(25.0, academic * 10)

    # Stock phrases
    stock = len(AI_MARKERS["stock_phrases"].findall(text))
    score += min(30.0, stock * 8)

    # Passive voice density
    passive = len(AI_MARKERS["passive_voice"].findall(text))
    word_count = len(text.split())
    if word_count > 0:
        passive_ratio = passive / word_count
        score += min(10.0, passive_ratio * 200)

    # Nominalizations
    nominals = len(AI_MARKERS["nominalizations"].findall(text))
    score += min(10.0, nominals * 3)

    # Vague generics
    vague = len(AI_MARKERS["vague_generics"].findall(text))
    score += min(10.0, vague * 5)

    return min(100.0, score)


def compute_repetition_entropy(words: list[str]) -> float:
    """Measure entropy of word repetition patterns."""
    if not words:
        return 0.0

    counts = Counter(words)
    total = len(words)

    # Shannon entropy of word distribution
    entropy = -sum((c/total) * math.log2(c/total) for c in counts.values())

    # Normalize by max possible entropy (log2 of vocabulary size)
    vocab_size = len(counts)
    if vocab_size > 1:
        max_entropy = math.log2(vocab_size)
        normalized = (entropy / max_entropy) * 100
    else:
        normalized = 0.0

    # Higher entropy = more uniform distribution = more AI-like
    # Wait, actually humans have higher entropy (more diverse)
    # AI repeats certain patterns, lowering entropy
    # So higher = more human
    return min(100.0, normalized)


def compute_sentence_opening_variety(sentences: list[str]) -> float:
    """Measure variety in how sentences begin."""
    if len(sentences) < 3:
        return 50.0

    openings = []
    for s in sentences:
        words = s.split()
        if words:
            # First word
            openings.append(words[0].lower())

    if not openings:
        return 50.0

    unique = len(set(openings))
    total = len(openings)

    variety = unique / total

    # Map: 0.3 -> 0, 0.9 -> 100
    return max(0.0, min(100.0, (variety - 0.3) / 0.6 * 100))


def compute_all_signals(text: str) -> StatisticalSignals:
    """Compute all statistical signals for the text."""
    words = _words(text)
    sentences = _sentences(text)
    paragraphs = _paragraphs(text)

    if not words:
        return StatisticalSignals(
            burstiness=50, vocab_richness=50, hapax_ratio=50,
            ngram_repetition=0, function_word_score=50,
            punctuation_entropy=50, syntactic_variation=50,
            paragraph_uniformity=50, readability_score=50,
            information_density=50, human_marker_score=0,
            ai_marker_score=0, repetition_entropy=50,
            sentence_opening_variety=50,
        )

    return StatisticalSignals(
        burstiness=compute_burstiness(sentences),
        vocab_richness=compute_vocab_richness(words),
        hapax_ratio=compute_hapax_ratio(words),
        ngram_repetition=compute_ngram_repetition(text),
        function_word_score=compute_function_word_score(words),
        punctuation_entropy=compute_punctuation_entropy(text),
        syntactic_variation=compute_syntactic_variation(sentences),
        paragraph_uniformity=compute_paragraph_uniformity(paragraphs),
        readability_score=compute_readability(text, words, sentences),
        information_density=compute_information_density(words),
        human_marker_score=compute_human_markers(text),
        ai_marker_score=compute_ai_markers(text),
        repetition_entropy=compute_repetition_entropy(words),
        sentence_opening_variety=compute_sentence_opening_variety(sentences),
    )
