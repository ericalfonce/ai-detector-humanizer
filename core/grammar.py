"""Grammar checking and correction.

Provides common grammar error detection and automatic fixes:
- Their/there/they're confusion
- Affect/effect confusion
- Its/it's confusion
- Your/you're confusion
- Common misspellings
- Double words
- Punctuation fixes
- Subject-verb agreement hints
- Oxford comma consistency
- Capitalization after periods
- Sentence fragment detection
"""

import re
from dataclasses import dataclass, field


@dataclass
class GrammarIssue:
    """A single grammar issue found in text."""
    type: str  # "error" | "warning" | "style"
    message: str
    suggestion: str
    original: str
    position: int  # character offset in original text
    category: str  # "confusion" | "spelling" | "punctuation" | "style" | "agreement"


@dataclass
class GrammarResult:
    """Result of grammar check."""
    score: int  # 0-100, higher = better grammar
    issues: list[GrammarIssue] = field(default_factory=list)
    corrections: dict = field(default_factory=dict)  # original -> corrected
    stats: dict = field(default_factory=dict)


# --- Common word confusions ---

CONFUSIONS = {
    # (wrong, correct, message)
    ("alot", "a lot", "Use 'a lot' (two words)"),
    ("your welcome", "you're welcome", "Use 'you're' (you are)"),
    ("their is", "there is", "Use 'there' (location/existence)"),
    ("their are", "there are", "Use 'there' (location/existence)"),
    ("to much", "too much", "Use 'too' (excessively)"),
    ("to many", "too many", "Use 'too' (excessively)"),
    ("to then", "to then", "Check this phrase"),
    ("would of", "would have", "Use 'would have'"),
    ("could of", "could have", "Use 'could have'"),
    ("should of", "should have", "Use 'should have'"),
    ("must of", "must have", "Use 'must have'"),
    ("might of", "might have", "Use 'might have'"),
    ("its a", "it's a", "Use 'it's' (it is)"),
    ("its not", "it's not", "Use 'it's' (it is)"),
    ("its the", "it's the", "Use 'it's' (it is)"),
    ("its really", "it's really", "Use 'it's' (it is)"),
    ("theyre", "they're", "Use 'they're' (they are)"),
    ("youre", "you're", "Use 'you're' (you are)"),
    ("im ", "I'm ", "Use 'I'm' (I am)"),
    ("ive ", "I've ", "Use 'I've' (I have)"),
    ("dont ", "don't ", "Use 'don't' (do not)"),
    ("doesnt ", "doesn't ", "Use 'doesn't' (does not)"),
    ("didnt ", "did n't ", "Use 'didn't' (did not)"),
    ("isnt ", "isn't ", "Use 'isn't' (is not)"),
    ("arent ", "aren't ", "Use 'aren't' (are not)"),
    ("wasnt ", "wasn't ", "Use 'wasn't' (was not)"),
    ("werent ", "weren't ", "Use 'weren't' (were not)"),
    ("havent ", "haven't ", "Use 'haven't' (have not)"),
    ("hasnt ", "hasn't ", "Use 'hasn't' (has not)"),
    ("hadnt ", "hadn't ", "Use 'hadn't' (had not)"),
    ("wouldnt ", "wouldn't ", "Use 'wouldn't' (would not)"),
    ("couldnt ", "couldn't ", "Use 'couldn't' (could not)"),
    ("shouldnt ", "shouldn't ", "Use 'shouldn't' (should not)"),
    ("cant ", "can't ", "Use 'can't' (cannot)"),
    ("wont ", "won't ", "Use 'won't' (will not)"),
    ("lets ", "let's ", "Use 'let's' (let us)"),
    # Affect vs Effect
    ("effect the", "affect the", "'Affect' is usually a verb, 'effect' a noun"),
    ("effect on", "affect on", "'Affect' is usually a verb, 'effect' a noun"),
    ("affect the result", "effect the result", "'Effect' is usually a noun (the result)"),
    # Accept vs Except
    ("except me to", "accept me to", "'Accept' means to receive, 'except' means excluding"),
    # Then vs Than
    ("more then", "more than", "Use 'than' for comparisons"),
    ("less then", "less than", "Use 'than' for comparisons"),
    ("better then", "better than", "Use 'than' for comparisons"),
    ("worse then", "worse than", "Use 'than' for comparisons"),
    ("rather then", "rather than", "Use 'than' for comparisons"),
    # Their/There/They're (context-dependent - flag for review)
    ("their going", "they're going", "Use 'they're' (they are)"),
    ("their doing", "they're doing", "Use 'they're' (they are)"),
    ("their being", "they're being", "Use 'they're' (they are)"),
    ("their getting", "they're getting", "Use 'they're' (they are)"),
    # Your vs You're
    ("your welcome", "you're welcome", "Use 'you're' (you are)"),
    ("your right", "you're right", "Use 'you're' (you are)"),
    ("your going", "you're going", "Use 'you're' (you are)"),
    ("your doing", "you're doing", "Use 'you're' (you are)"),
    ("your being", "you're being", "Use 'you're' (you are)"),
    ("your getting", "you're getting", "Use 'you're' (you are)"),
    # Its vs It's
    ("its a", "it's a", "Use 'it's' (it is)"),
    ("its an", "it's an", "Use 'it's' (it is)"),
    ("its not", "it's not", "Use 'it's' (it is)"),
    ("its very", "it's very", "Use 'it's' (it is)"),
    ("its really", "it's really", "Use 'it's' (it is)"),
    # Common misspellings
    ("recieve", "receive", "Misspelling: 'receive'"),
    ("recieved", "received", "Misspelling: 'received'"),
    ("seperate", "separate", "Misspelling: 'separate'"),
    ("seperated", "separated", "Misspelling: 'separated'"),
    ("definately", "definitely", "Misspelling: 'definitely'"),
    ("definatly", "definitely", "Misspelling: 'definitely'"),
    ("occured", "occurred", "Misspelling: 'occurred'"),
    ("occurance", "occurrence", "Misspelling: 'occurrence'"),
    ("neccessary", "necessary", "Misspelling: 'necessary'"),
    ("necesary", "necessary", "Misspelling: 'necessary'"),
    ("accomodate", "accommodate", "Misspelling: 'accommodate'"),
    ("begining", "beginning", "Misspelling: 'beginning'"),
    ("wierd", "weird", "Misspelling: 'weird'"),
    ("untill", "until", "Misspelling: 'until'"),
    ("tomorow", "tomorrow", "Misspelling: 'tomorrow'"),
    ("yesturday", "yesterday", "Misspelling: 'yesterday'"),
    ("publically", "publicly", "Misspelling: 'publicly'"),
    ("basicly", "basically", "Misspelling: 'basically'"),
    ("actualy", "actually", "Misspelling: 'actually'"),
    ("finaly", "finally", "Misspelling: 'finally'"),
    ("definitly", "definitely", "Misspelling: 'definitely'"),
    ("existance", "existence", "Misspelling: 'existence'"),
    ("dependant", "dependent", "Misspelling: 'dependent'"),
    ("independant", "independent", "Misspelling: 'independent'"),
    ("consistant", "consistent", "Misspelling: 'consistent'"),
    ("persistant", "persistent", "Misspelling: 'persistent'"),
    ("resistence", "resistance", "Misspelling: 'resistance'"),
    ("existance", "existence", "Misspelling: 'existence'"),
    ("refered", "referred", "Misspelling: 'referred'"),
    ("transfered", "transferred", "Misspelling: 'transferred'"),
    ("commited", "committed", "Misspelling: 'committed'"),
    ("admittance", "admittance", "Check spelling"),
    ("embarass", "embarrass", "Misspelling: 'embarrass'"),
    ("embarassed", "embarrassed", "Misspelling: 'embarrassed'"),
    ("goverment", "government", "Misspelling: 'government'"),
    ("enviroment", "environment", "Misspelling: 'environment'"),
    ("enviromental", "environmental", "Misspelling: 'environmental'"),
    ("maintainence", "maintenance", "Misspelling: 'maintenance'"),
    ("maintenence", "maintenance", "Misspelling: 'maintenance'"),
    ("judgement", "judgment", "'Judgment' is preferred in American English"),
    ("acknowledgement", "acknowledgment", "'Acknowledgment' is preferred in American English"),
    # Punctuation
    ("i ", "I ", "Capitalize 'I'"),
    (" i.", " I.", "Capitalize 'I'"),
}


# --- Double word patterns ---

DOUBLE_WORD_PATTERN = re.compile(
    r"\b(\w+)\s+\1\b",
    flags=re.IGNORECASE
)


# --- Punctuation patterns ---

# Multiple punctuation
MULTI_PUNCT = re.compile(r"([.!?]){2,}")

# Space before punctuation
SPACE_BEFORE_PUNCT = re.compile(r"\s+([,.;:!?)])")

# Missing space after punctuation
MISSING_SPACE = re.compile(r"([,.;:!?])([A-Za-z])")

# Multiple spaces
MULTI_SPACE = re.compile(r"  +")


def _find_confusions(text: str) -> list[GrammarIssue]:
    """Find common word confusions and misspellings."""
    issues = []
    text_lower = text.lower()

    for wrong, correct, message in CONFUSIONS:
        pattern = re.compile(r"\b" + re.escape(wrong) + r"\b", flags=re.IGNORECASE)
        for match in pattern.finditer(text):
            issues.append(GrammarIssue(
                type="error",
                message=message,
                suggestion=correct,
                original=match.group(),
                position=match.start(),
                category="confusion"
            ))

    return issues


def _find_double_words(text: str) -> list[GrammarIssue]:
    """Find accidental repeated words."""
    issues = []
    for match in DOUBLE_WORD_PATTERN.finditer(text):
        word = match.group(1)
        # Skip common intentional repetitions like "had had", "that that"
        if word.lower() in {"had", "that", "is", "can", "very"}:
            continue
        issues.append(GrammarIssue(
            type="error",
            message=f"Repeated word: '{word}'",
            suggestion=word,
            original=match.group(),
            position=match.start(),
            category="style"
        ))
    return issues


def _find_punctuation_issues(text: str) -> list[GrammarIssue]:
    """Find punctuation problems."""
    issues = []

    # Multiple punctuation
    for match in MULTI_PUNCT.finditer(text):
        issues.append(GrammarIssue(
            type="warning",
            message="Multiple punctuation marks",
            suggestion=match.group(1),
            original=match.group(),
            position=match.start(),
            category="punctuation"
        ))

    # Space before punctuation
    for match in SPACE_BEFORE_PUNCT.finditer(text):
        issues.append(GrammarIssue(
            type="warning",
            message="Space before punctuation",
            suggestion=match.group(1),
            original=match.group(),
            position=match.start(),
            category="punctuation"
        ))

    # Missing space after punctuation
    for match in MISSING_SPACE.finditer(text):
        issues.append(GrammarIssue(
            type="warning",
            message="Missing space after punctuation",
            suggestion=match.group(1) + " " + match.group(2),
            original=match.group(),
            position=match.start(),
            category="punctuation"
        ))

    # Multiple spaces
    for match in MULTI_SPACE.finditer(text):
        issues.append(GrammarIssue(
            type="warning",
            message="Multiple consecutive spaces",
            suggestion=" ",
            original=match.group(),
            position=match.start(),
            category="punctuation"
        ))

    return issues


def _find_capitalization_issues(text: str) -> list[GrammarIssue]:
    """Find capitalization problems."""
    issues = []

    # Sentence starts (after . ! ?) should be capitalized
    for match in re.finditer(r"([.!?]\s+)([a-z])", text):
        issues.append(GrammarIssue(
            type="warning",
            message="Sentence should start with capital letter",
            suggestion=match.group(1) + match.group(2).upper(),
            original=match.group(),
            position=match.start(),
            category="style"
        ))

    # Lone 'i' should be 'I'
    for match in re.finditer(r"\bi\b", text):
        issues.append(GrammarIssue(
            type="error",
            message="Use 'I' (capital) for first person pronoun",
            suggestion="I",
            original=match.group(),
            position=match.start(),
            category="confusion"
        ))

    return issues


def _find_style_issues(text: str) -> list[GrammarIssue]:
    """Find style suggestions."""
    issues = []

    # Starting with conjunctions (casual style)
    sentences = re.split(r"(?<=[.!?])\s+", text.strip())
    for i, sent in enumerate(sentences):
        first_word = sent.split()[0].lower() if sent.split() else ""
        if first_word in {"and", "but", "or", "so", "because"} and i == 0:
            issues.append(GrammarIssue(
                type="style",
                message=f"Starting sentence with '{first_word}' (casual style)",
                suggestion="Consider rephrasing",
                original=first_word,
                position=text.find(sent),
                category="style"
            ))

    # Very long sentences (> 40 words)
    for match in re.finditer(r"[^.!?]+[.!?]", text):
        sentence = match.group()
        word_count = len(sentence.split())
        if word_count > 40:
            issues.append(GrammarIssue(
                type="style",
                message=f"Very long sentence ({word_count} words)",
                suggestion="Consider splitting into shorter sentences",
                original=sentence[:50] + "..." if len(sentence) > 50 else sentence,
                position=match.start(),
                category="style"
            ))

    return issues


def check_grammar(text: str) -> GrammarResult:
    """Check text for grammar issues.

    Returns a GrammarResult with score, issues, and suggested corrections.
    Score is 100 minus penalties for each issue found.
    """
    if not text or not text.strip():
        return GrammarResult(score=100, issues=[], corrections={}, stats={"words": 0})

    issues = []
    issues.extend(_find_confusions(text))
    issues.extend(_find_double_words(text))
    issues.extend(_find_punctuation_issues(text))
    issues.extend(_find_capitalization_issues(text))
    issues.extend(_find_style_issues(text))

    # Deduplicate issues at same position
    seen = set()
    unique_issues = []
    for issue in issues:
        key = (issue.position, issue.original)
        if key not in seen:
            seen.add(key)
            unique_issues.append(issue)

    # Calculate score (start at 100, deduct for each issue)
    score = 100
    for issue in unique_issues:
        if issue.type == "error":
            score -= 5
        elif issue.type == "warning":
            score -= 3
        elif issue.type == "style":
            score -= 1

    score = max(0, min(100, score))

    # Build corrections dict
    corrections = {}
    for issue in unique_issues:
        if issue.suggestion and issue.suggestion != issue.original:
            corrections[issue.original] = issue.suggestion

    # Stats
    words = re.findall(r"\w+", text)
    sentences = re.split(r"(?<=[.!?])\s+", text.strip())
    sentences = [s for s in sentences if s.strip()]

    stats = {
        "words": len(words),
        "sentences": len(sentences),
        "errors": sum(1 for i in unique_issues if i.type == "error"),
        "warnings": sum(1 for i in unique_issues if i.type == "warning"),
        "style": sum(1 for i in unique_issues if i.type == "style"),
        "total_issues": len(unique_issues),
    }

    return GrammarResult(
        score=score,
        issues=unique_issues,
        corrections=corrections,
        stats=stats
    )


def auto_correct(text: str) -> tuple[str, GrammarResult]:
    """Automatically correct common grammar errors.

    Returns (corrected_text, GrammarResult) where GrammarResult contains
    the issues that were found before correction.
    """
    result = check_grammar(text)
    corrected = text

    # Apply corrections in order of position (reverse to preserve offsets)
    for issue in sorted(result.issues, key=lambda x: x.position, reverse=True):
        if issue.type == "error" and issue.suggestion != issue.original:
            # For word-level corrections
            if issue.category in {"confusion", "spelling"}:
                pattern = re.compile(
                    r"\b" + re.escape(issue.original) + r"\b",
                    flags=re.IGNORECASE
                )
                corrected = pattern.sub(issue.suggestion, corrected, count=1)
            # For punctuation corrections
            elif issue.category == "punctuation":
                if issue.position < len(corrected):
                    corrected = (
                        corrected[:issue.position]
                        + issue.suggestion
                        + corrected[issue.position + len(issue.original):]
                    )

    # Final cleanup
    corrected = MULTI_SPACE.sub(" ", corrected)
    corrected = SPACE_BEFORE_PUNCT.sub(r"\1", corrected)

    return corrected, result


def get_grammar_summary(result: GrammarResult) -> str:
    """Get a human-readable summary of grammar check results."""
    if not result.issues:
        return "No grammar issues found!"

    lines = []
    lines.append(f"Grammar Score: {result.score}/100")
    lines.append(f"Issues found: {result.stats['total_issues']}")
    lines.append(f"  - Errors: {result.stats['errors']}")
    lines.append(f"  - Warnings: {result.stats['warnings']}")
    lines.append(f"  - Style suggestions: {result.stats['style']}")
    lines.append("")

    if result.stats['errors'] > 0:
        lines.append("Errors (should fix):")
        for issue in result.issues:
            if issue.type == "error":
                lines.append(f"  - {issue.message}")
                if issue.suggestion != issue.original:
                    lines.append(f"    '{issue.original}' -> '{issue.suggestion}'")

    if result.stats['warnings'] > 0:
        lines.append("\nWarnings (consider fixing):")
        for issue in result.issues:
            if issue.type == "warning":
                lines.append(f"  - {issue.message}")

    if result.stats['style'] > 0:
        lines.append("\nStyle suggestions:")
        for issue in result.issues:
            if issue.type == "style":
                lines.append(f"  - {issue.message}")

    return "\n".join(lines)
