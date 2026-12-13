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

# AI model fingerprint patterns
AI_MODEL_SIGNATURES = {
    "GPT-4 / ChatGPT": {
        "phrases": [
            "i hope this helps", "let me know if", "as an ai",
            "i'd be happy to", "great question", "absolutely!",
            "of course!", "certainly!", "i apologize",
            "it's important to note", "delve into", "tapestry",
            "multifaceted", "testament to", "boasts",
        ],
        "style": ["em_dash_heavy", "hedge_words", "polite_openings"],
        "weight": 0.8,
    },
    "Claude / Anthropic": {
        "phrases": [
            "i think it's", "to be honest", "that said",
            "i'd argue", "it's worth noting", "i'm not sure",
            "let me think", "interesting question",
            "i appreciate", "i should mention",
        ],
        "style": ["balanced_view", "hedging", "thoughtful_transitions"],
        "weight": 0.75,
    },
    "Gemini / Bard": {
        "phrases": [
            "as an ai assistant", "i can help with",
            "here's what", "let's explore", "that's a great",
            "i understand", "great point",
        ],
        "style": ["structured_lists", "enthusiastic", "bullet_points"],
        "weight": 0.7,
    },
    "Llama / Meta AI": {
        "phrases": [
            "based on my understanding", "from my knowledge",
            "it's worth mentioning", "in summary",
        ],
        "style": ["concise", "direct"],
        "weight": 0.65,
    },
    "Generic AI (uncertain)": {
        "phrases": [
            "furthermore", "moreover", "in conclusion",
            "it is important to note", "plays a crucial role",
            "in today's fast-paced world", "a myriad of",
        ],
        "style": ["uniform_length", "low_contractions", "stock_phrases"],
        "weight": 0.5,
    },
}


@dataclass
class DetectionResult:
    score: float  # 0 - 100
    verdict: str  # "likely human" | "mixed" | "likely AI"
    signals: dict = field(default_factory=dict)
    flagged_phrases: list = field(default_factory=list)
    ai_model_guess: str = ""  # Which AI likely wrote this
    ai_confidence: float = 0.0  # 0-100 confidence in model guess
    checked_with: str = "ScholarReport AI Detector v1.0"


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


def _formatting_density(text: str) -> float:
    """Detect heavy markdown/formatting structure (AI-like)."""
    indicators = 0
    total_indicators = 0

    # Headers (## or #)
    headers = len(re.findall(r"^#{1,6}\s", text, re.MULTILINE))
    total_indicators += 3
    indicators += min(3, headers)

    # Bullet points / numbered lists
    bullets = len(re.findall(r"^\s*[-*•]\s", text, re.MULTILINE))
    numbered = len(re.findall(r"^\s*\d+\.\s", text, re.MULTILINE))
    total_indicators += 3
    indicators += min(3, (bullets + numbered) // 3)

    # Tables (markdown pipe tables)
    tables = len(re.findall(r"^\|.*\|", text, re.MULTILINE))
    total_indicators += 2
    indicators += min(2, tables // 3)

    # Links (especially image links)
    links = len(re.findall(r"\[.*?\]\(.*?\)", text))
    total_indicators += 3
    indicators += min(3, links // 2)

    # Bold/italic formatting
    bold = len(re.findall(r"\*\*.*?\*\*", text))
    italic = len(re.findall(r"(?<!\*)\*(?!\*).*?(?<!\*)\*(?!\*)", text))
    total_indicators += 2
    indicators += min(2, (bold + italic) // 4)

    return indicators / total_indicators if total_indicators > 0 else 0.0


def _openai_url_count(text: str) -> int:
    """Count OpenAI CDN URLs (clear AI indicator)."""
    return len(re.findall(r"images\.openai\.com|openai\.com/static", text, flags=re.IGNORECASE))


def _educational_structure_score(text: str) -> float:
    """Detect formulaic educational/tutorial AI writing patterns."""
    patterns = [
        r"(?i)^simple example",
        r"(?i)^for example",
        r"(?i)^imagine ",
        r"(?i)^think of it",
        r"(?i)^in (?:this|the) (?:section|chapter|part)",
        r"(?i)^test your understanding",
        r"(?i)^knowledge check",
        r"(?i)^\d+\.\s+\*\*",  # Numbered bold section headers
        r"(?i)^my recommendation",
        r"(?i)^i recommend",
        r"(?i)^let's (?:explore|learn|understand)",
        r"(?i)^here's (?:a|an|how|what|why)",
        r"(?i)^did you know",
        r"(?i)^key (?:point|takeaway|concept)",
        r"(?i)^in summary",
        r"(?i)^to summarize",
    ]
    matches = sum(1 for p in patterns if re.search(p, text, re.MULTILINE))
    return min(100.0, matches * 15.0)


def _sentence_structure_uniformity(text: str) -> float:
    """Measure how uniform sentence structures are (AI-like)."""
    sentences = _sentences(text)
    if len(sentences) < 3:
        return 0.0

    # Check for similar sentence openers
    openers = []
    for s in sentences:
        words = s.split()[:3]
        if words:
            openers.append(" ".join(words).lower())

    # Count repeated openers
    from collections import Counter
    opener_counts = Counter(openers)
    max_repeat = max(opener_counts.values()) if opener_counts else 0
    repeat_ratio = max_repeat / len(openers) if openers else 0

    # Check for similar sentence lengths
    lengths = [len(s.split()) for s in sentences]
    if len(lengths) >= 3:
        avg_length = sum(lengths) / len(lengths)
        variance = sum((l - avg_length) ** 2 for l in lengths) / len(lengths)
        cv = (variance ** 0.5) / avg_length if avg_length > 0 else 0
        # Low coefficient of variation = uniform = AI-like
        uniformity = max(0, 1 - cv * 3) * 100
    else:
        uniformity = 0

    # Combine opener repetition and length uniformity
    return (repeat_ratio * 40 + uniformity * 0.6)


def _list_density(text: str) -> float:
    """Measure density of list items (AI loves lists)."""
    lines = text.strip().split("\n")
    if not lines:
        return 0.0

    list_items = sum(1 for l in lines if re.match(r"^\s*([-*•]|\d+\.)\s", l))
    return list_items / len(lines) * 100


def _guess_ai_model(text: str, signals: dict) -> tuple[str, float]:
    """Guess which AI model likely generated the text."""
    text_lower = text.lower()
    model_scores = {}

    for model_name, model_info in AI_MODEL_SIGNATURES.items():
        score = 0.0

        # Check phrase matches
        for phrase in model_info["phrases"]:
            if phrase.lower() in text_lower:
                score += model_info["weight"]

        # Check style signals
        style = model_info.get("style", [])
        if "em_dash_heavy" in style and signals.get("em_dash_rate", 0) > 0.015:
            score += 0.3
        if "low_contractions" in style and signals.get("contraction_rate", 1) < 0.01:
            score += 0.3
        if "uniform_length" in style and signals.get("sentence_uniformity", 0) > 70:
            score += 0.3
        if "stock_phrases" in style and signals.get("cliche_phrases", 0) > 50:
            score += 0.4
        if "hedge_words" in style:
            hedge_count = sum(1 for w in ["perhaps", "might", "could", "possibly", "arguably"] if w in text_lower)
            score += min(0.3, hedge_count * 0.1)
        if "balanced_view" in style:
            if "on the other hand" in text_lower or "however" in text_lower:
                score += 0.2
        if "polite_openings" in style:
            if any(p in text_lower for p in ["i hope", "great question", "absolutely", "of course"]):
                score += 0.3
        if "enthusiastic" in style:
            if any(p in text_lower for p in ["great", "excellent", "wonderful", "fantastic"]):
                score += 0.2
        if "structured_lists" in style:
            if re.search(r"^\s*[-*•]\s", text, re.MULTILINE):
                score += 0.2

        if score > 0:
            model_scores[model_name] = score

    if not model_scores:
        return "Unknown", 0.0

    # Get best match
    best_model = max(model_scores, key=model_scores.get)
    best_score = model_scores[best_model]

    # Normalize confidence to 0-100
    total = sum(model_scores.values())
    confidence = (best_score / total * 100) if total > 0 else 0
    confidence = min(95, max(10, confidence))  # Cap at 95%, floor at 10%

    return best_model, round(confidence, 1)


def detect(text: str) -> DetectionResult:
    if not text or not text.strip():
        return DetectionResult(
            0.0, "likely human", {"note": "empty input"}, [],
            "", 0.0, "ScholarReport AI Detector v1.0"
        )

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

    # --- Signal 7: formatting density (markdown structure) ---
    formatting = _formatting_density(text)
    signal7 = formatting * 100.0
    score += signal7 * 0.25
    signals["formatting_density"] = round(signal7, 1)

    # --- Signal 8: OpenAI URL presence (definitive AI indicator) ---
    openai_urls = _openai_url_count(text)
    signal8 = min(100.0, openai_urls * 60.0)  # Each URL = 60 points, max 100
    score += signal8 * 0.30
    signals["openai_urls"] = openai_urls

    # --- Signal 9: educational/tutorial structure patterns ---
    edu_score = _educational_structure_score(text)
    signal9 = edu_score
    score += signal9 * 0.20
    signals["edu_structure"] = round(signal9, 1)

    # --- Signal 10: sentence structure uniformity ---
    structure_uniform = _sentence_structure_uniformity(text)
    signal10 = structure_uniform
    score += signal10 * 0.15
    signals["structure_uniformity"] = round(signal10, 1)

    # --- Signal 11: list density (AI loves bullet points) ---
    list_density = _list_density(text)
    signal11 = min(100.0, list_density * 4.0)
    score += signal11 * 0.15
    signals["list_density"] = round(list_density, 1)

    # --- Signal 12: zero contractions + formal tone = AI ---
    if contraction_rate < 0.005 and word_count > 50:
        signal12 = 100.0
        score += signal12 * 0.15
        signals["formal_no_contractions"] = 100.0

    # --- Signal 13: quiz/assessment format (very AI-like) ---
    quiz_patterns = [
        r"(?i)knowledge check",
        r"(?i)test your understanding",
        r"(?i)0/\d+ answered",
        r"(?i)submit answers",
        r"(?i)^\d+\.\s+What does",
        r"(?i)^\d+\.\s+Which ",
    ]
    quiz_matches = sum(1 for p in quiz_patterns if re.search(p, text, re.MULTILINE))
    if quiz_matches > 0:
        signal13 = min(100.0, quiz_matches * 30.0)
        score += signal13 * 0.15
        signals["quiz_format"] = round(signal13, 1)

    # --- Signal 14: image placeholder links (AI generates these) ---
    image_links = len(re.findall(r"\[.*?\]\(https://images\.", text))
    if image_links > 0:
        signal14 = min(100.0, image_links * 40.0)
        score += signal14 * 0.20
        signals["ai_image_links"] = image_links

    # Blend and clamp
    final = max(0.0, min(100.0, score))

    if final < 40:
        verdict = "likely human"
    elif final <= 70:
        verdict = "mixed"
    else:
        verdict = "likely AI"

    # Guess AI model if score suggests AI
    ai_model = ""
    ai_confidence = 0.0
    if final >= 40:  # Only guess if there's some AI signal
        ai_model, ai_confidence = _guess_ai_model(text, signals)
        # Override if OpenAI URLs present (definitive ChatGPT indicator)
        if signals.get("openai_urls", 0) > 0:
            ai_model = "GPT-4 / ChatGPT"
            ai_confidence = min(98.0, 70.0 + signals.get("openai_urls", 0) * 14.0)

    return DetectionResult(
        round(final, 1), verdict, signals, flagged_phrases,
        ai_model, ai_confidence, "ScholarReport AI Detector v1.0"
    )
