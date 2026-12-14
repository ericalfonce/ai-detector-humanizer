"""Production-grade AI text detection.

Combines heuristic signals with advanced statistical analysis for
industrial-strength detection. 14 weighted signals, none dominant.

.. note::
    This is a **statistical signal-blender**, not proof. A human
    can write formulaically and trigger it; an AI can be edited to pass it.
"""

from dataclasses import dataclass, field
import re
import statistics

from . import signatures
from .advanced_stats import compute_all_signals, StatisticalSignals

HUMAN_FILLER_BASELINE = 0.01


# --- AI model fingerprints ---
AI_MODEL_SIGNATURES = {
    "GPT-4 / ChatGPT": {
        "phrases": [
            "i hope this helps", "let me know if", "as an ai",
            "i'd be happy to", "great question", "absolutely!",
            "of course!", "certainly!", "i apologize",
            "it's important to note", "delve into", "tapestry",
            "multifaceted", "testament to", "boasts",
            "i hope you", "happy to help", "feel free to",
            "here's a", "let's explore", "great point",
        ],
        "style": ["em_dash_heavy", "hedge_words", "polite_openings"],
        "weight": 0.85,
    },
    "Claude / Anthropic": {
        "phrases": [
            "i think it's", "to be honest", "that said",
            "i'd argue", "it's worth noting", "i'm not sure",
            "let me think", "interesting question",
            "i appreciate", "i should mention",
            "i want to be clear", "to be direct",
            "i'll be honest", "full disclosure",
        ],
        "style": ["balanced_view", "hedging", "thoughtful_transitions"],
        "weight": 0.80,
    },
    "Gemini / Bard": {
        "phrases": [
            "as an ai assistant", "i can help with",
            "here's what", "let's explore", "that's a great",
            "i understand", "great point",
            "i'd be happy to", "of course",
            "here are some", "let me know",
        ],
        "style": ["structured_lists", "enthusiastic", "bullet_points"],
        "weight": 0.75,
    },
    "Llama / Meta AI": {
        "phrases": [
            "based on my understanding", "from my knowledge",
            "it's worth mentioning", "in summary",
            "i believe that", "it seems that",
        ],
        "style": ["concise", "direct"],
        "weight": 0.70,
    },
    "Generic AI (uncertain)": {
        "phrases": [
            "furthermore", "moreover", "in conclusion",
            "it is important to note", "plays a crucial role",
            "in today's fast-paced world", "a myriad of",
            "additionally", "consequently", "thus",
            "it should be noted", "it is worth noting",
        ],
        "style": ["uniform_length", "low_contractions", "stock_phrases"],
        "weight": 0.55,
    },
}


@dataclass
class DetectionResult:
    score: float  # 0 - 100
    verdict: str  # "likely human" | "mixed" | "likely AI"
    signals: dict = field(default_factory=dict)
    flagged_phrases: list = field(default_factory=list)
    ai_model_guess: str = ""
    ai_confidence: float = 0.0
    checked_with: str = "ScholarReport AI Detector v2.0"
    confidence_level: str = "medium"  # low, medium, high, very high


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
    indicators = 0
    total_indicators = 0

    headers = len(re.findall(r"^#{1,6}\s", text, re.MULTILINE))
    total_indicators += 3
    indicators += min(3, headers)

    bullets = len(re.findall(r"^\s*[-*•]\s", text, re.MULTILINE))
    numbered = len(re.findall(r"^\s*\d+\.\s", text, re.MULTILINE))
    total_indicators += 3
    indicators += min(3, (bullets + numbered) // 3)

    tables = len(re.findall(r"^\|.*\|", text, re.MULTILINE))
    total_indicators += 2
    indicators += min(2, tables // 3)

    links = len(re.findall(r"\[.*?\]\(.*?\)", text))
    total_indicators += 3
    indicators += min(3, links // 2)

    bold = len(re.findall(r"\*\*.*?\*\*", text))
    italic = len(re.findall(r"(?<!\*)\*(?!\*).*?(?<!\*)\*(?!\*)", text))
    total_indicators += 2
    indicators += min(2, (bold + italic) // 4)

    return indicators / total_indicators if total_indicators > 0 else 0.0


def _openai_url_count(text: str) -> int:
    return len(re.findall(r"images\.openai\.com|openai\.com/static", text, flags=re.IGNORECASE))


def _educational_structure_score(text: str) -> float:
    patterns = [
        r"(?i)^simple example",
        r"(?i)^for example",
        r"(?i)^imagine ",
        r"(?i)^think of it",
        r"(?i)^in (?:this|the) (?:section|chapter|part)",
        r"(?i)^test your understanding",
        r"(?i)^knowledge check",
        r"(?i)^\d+\.\s+\*\*",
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
    sentences = _sentences(text)
    if len(sentences) < 3:
        return 0.0

    openers = []
    for s in sentences:
        words = s.split()[:3]
        if words:
            openers.append(" ".join(words).lower())

    from collections import Counter
    opener_counts = Counter(openers)
    max_repeat = max(opener_counts.values()) if opener_counts else 0
    repeat_ratio = max_repeat / len(openers) if openers else 0

    lengths = [len(s.split()) for s in sentences]
    if len(lengths) >= 3:
        avg_length = sum(lengths) / len(lengths)
        variance = sum((l - avg_length) ** 2 for l in lengths) / len(lengths)
        cv = (variance ** 0.5) / avg_length if avg_length > 0 else 0
        uniformity = max(0, 1 - cv * 3) * 100
    else:
        uniformity = 0

    return (repeat_ratio * 40 + uniformity * 0.6)


def _list_density(text: str) -> float:
    lines = text.strip().split("\n")
    if not lines:
        return 0.0
    list_items = sum(1 for l in lines if re.match(r"^\s*([-*•]|\d+\.)\s", l))
    return list_items / len(lines) * 100


def _guess_ai_model(text: str, signals: dict) -> tuple[str, float]:
    text_lower = text.lower()
    model_scores = {}

    for model_name, model_info in AI_MODEL_SIGNATURES.items():
        score = 0.0
        for phrase in model_info["phrases"]:
            if phrase.lower() in text_lower:
                score += model_info["weight"]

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

    best_model = max(model_scores, key=model_scores.get)
    best_score = model_scores[best_model]
    total = sum(model_scores.values())
    confidence = (best_score / total * 100) if total > 0 else 0
    confidence = min(95, max(10, confidence))

    return best_model, round(confidence, 1)


def detect(text: str) -> DetectionResult:
    if not text or not text.strip():
        return DetectionResult(
            0.0, "likely human", {"note": "empty input"}, [],
            "", 0.0, "ScholarReport AI Detector v2.0", "none"
        )

    words = _words(text)
    sentences = _sentences(text)
    word_count = len(words)
    signals = {}
    score = 0.0

    # --- Compute all advanced statistical signals ---
    stats = compute_all_signals(text)

    # === HEURISTIC SIGNALS (original 6) ===

    # Signal 1: cliché phrase matches
    flagged_phrases = []
    cliche_contribution = 0.0
    for phrase, weight in signatures.CLICHES.items():
        n = _count_occurrences(text, phrase)
        if n == 0:
            continue
        cliche_contribution += sum(weight * (0.6 ** i) for i in range(n))
        flagged_phrases.append({"phrase": phrase, "count": n, "weight": weight})
    signal1 = min(100.0, cliche_contribution * 6.0)
    score += signal1 * 0.20
    signals["cliche_phrases"] = round(signal1, 1)

    # Signal 2: filler-word density
    filler = sum(1 for w in words if w.lower() in signatures.FILLER_WORDS)
    density = filler / word_count
    excess = max(0.0, density - HUMAN_FILLER_BASELINE)
    signal2 = min(100.0, (excess / 0.03) * 100.0)
    score += signal2 * 0.10
    signals["filler_density"] = round(density * 100, 2)

    # Signal 3: sentence-length uniformity
    if len(sentences) >= 3:
        var = _sentence_len_variance(sentences)
        signal3 = min(100.0, max(0.0, (3.5 - var) / 3.5) * 100.0)
    else:
        signal3 = 0.0
    score += signal3 * 0.08
    signals["sentence_uniformity"] = round(signal3, 1)

    # Signal 4: contraction rate
    contractions = _count_contractions(text)
    contraction_rate = contractions / word_count
    signal4 = min(100.0, max(0.0, (0.02 - contraction_rate) / 0.02) * 100.0)
    score += signal4 * 0.08
    signals["contraction_rate"] = round(contraction_rate * 100, 2)

    # Signal 5: em-dash overuse
    dash_rate = _em_dash_rate(text)
    signal5 = min(100.0, dash_rate / 0.02 * 100.0)
    score += signal5 * 0.04
    signals["em_dash_rate"] = round(dash_rate * 100, 2)

    # Signal 6: triadic listing
    triadic = _triadic_frequency(text)
    signal6 = min(100.0, triadic / 0.30 * 100.0)
    score += signal6 * 0.04
    signals["triadic_lists"] = round(triadic, 2)

    # === ADVANCED STATISTICAL SIGNALS (7-14) ===

    # Signal 7: Burstiness (low = AI)
    signal7 = 100.0 - stats.burstiness  # Invert: low burstiness = high AI score
    score += signal7 * 0.12
    signals["low_burstiness"] = round(signal7, 1)

    # Signal 8: Vocabulary richness (low = AI)
    signal8 = 100.0 - stats.vocab_richness
    score += signal8 * 0.08
    signals["low_vocab_richness"] = round(signal8, 1)

    # Signal 9: N-gram repetition (high = AI)
    signal9 = stats.ngram_repetition
    score += signal9 * 0.10
    signals["ngram_repetition"] = round(signal9, 1)

    # Signal 10: AI marker score (high = AI)
    signal10 = stats.ai_marker_score
    score += signal10 * 0.12
    signals["ai_markers"] = round(signal10, 1)

    # Signal 11: Human marker score (low = AI)
    signal11 = 100.0 - stats.human_marker_score
    score += signal11 * 0.10
    signals["lack_human_markers"] = round(signal11, 1)

    # Signal 12: Sentence opening variety (low = AI)
    signal12 = 100.0 - stats.sentence_opening_variety
    score += signal12 * 0.06
    signals["uniform_openings"] = round(signal12, 1)

    # Signal 13: Syntactic variation (low = AI)
    signal13 = 100.0 - stats.syntactic_variation
    score += signal13 * 0.06
    signals["low_syntactic_var"] = round(signal13, 1)

    # Signal 14: Paragraph uniformity (high = AI)
    signal14 = stats.paragraph_uniformity
    score += signal14 * 0.05
    signals["para_uniformity"] = round(signal14, 1)

    # === FORMAT/STRUCTURE SIGNALS (15-20) ===

    # Signal 15: Formatting density
    formatting = _formatting_density(text)
    signal15 = formatting * 100.0
    score += signal15 * 0.15
    signals["formatting_density"] = round(signal15, 1)

    # Signal 16: OpenAI URLs (definitive)
    openai_urls = _openai_url_count(text)
    signal16 = min(100.0, openai_urls * 60.0)
    score += signal16 * 0.25
    signals["openai_urls"] = openai_urls

    # Signal 17: Educational structure
    edu_score = _educational_structure_score(text)
    signal17 = edu_score
    score += signal17 * 0.12
    signals["edu_structure"] = round(signal17, 1)

    # Signal 18: Structure uniformity
    structure_uniform = _sentence_structure_uniformity(text)
    signal18 = structure_uniform
    score += signal18 * 0.08
    signals["structure_uniformity"] = round(signal18, 1)

    # Signal 19: List density
    list_density = _list_density(text)
    signal19 = min(100.0, list_density * 4.0)
    score += signal19 * 0.10
    signals["list_density"] = round(list_density, 1)

    # Signal 20: Zero contractions + formal tone
    if contraction_rate < 0.005 and word_count > 50:
        signal20 = 100.0
        score += signal20 * 0.12
        signals["formal_no_contractions"] = 100.0

    # Signal 21: Quiz/assessment format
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
        signal21 = min(100.0, quiz_matches * 30.0)
        score += signal21 * 0.12
        signals["quiz_format"] = round(signal21, 1)

    # Signal 22: AI image links
    image_links = len(re.findall(r"\[.*?\]\(https://images\.", text))
    if image_links > 0:
        signal22 = min(100.0, image_links * 40.0)
        score += signal22 * 0.18
        signals["ai_image_links"] = image_links

    # Blend and clamp
    final = max(0.0, min(100.0, score))

    # Determine confidence level based on number of strong signals
    strong_signals = sum(1 for v in signals.values() if isinstance(v, (int, float)) and v > 70)
    if strong_signals >= 8:
        confidence_level = "very high"
    elif strong_signals >= 5:
        confidence_level = "high"
    elif strong_signals >= 3:
        confidence_level = "medium"
    else:
        confidence_level = "low"

    if final < 40:
        verdict = "likely human"
    elif final <= 70:
        verdict = "mixed"
    else:
        verdict = "likely AI"

    # Guess AI model
    ai_model = ""
    ai_confidence = 0.0
    if final >= 40:
        ai_model, ai_confidence = _guess_ai_model(text, signals)
        if signals.get("openai_urls", 0) > 0:
            ai_model = "GPT-4 / ChatGPT"
            ai_confidence = min(99.0, 75.0 + signals.get("openai_urls", 0) * 12.0)

    return DetectionResult(
        round(final, 1), verdict, signals, flagged_phrases,
        ai_model, ai_confidence, "ScholarReport AI Detector v2.0",
        confidence_level
    )
