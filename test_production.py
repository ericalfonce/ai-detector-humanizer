from core.detector import detect
from core.humanizer import humanize_with_scores

# Test 1: Clearly AI text
ai_text = """In today's fast-paced digital age, it is important to note that artificial intelligence is revolutionizing the way we work. Furthermore, a myriad of industries are leveraging robust and seamless solutions to enhance their workflows. Moreover, AI plays a crucial role in navigating the landscape of modern technology.

It cannot be overstated that the power of technology is unlocking the potential of innovative solutions. In conclusion, this comprehensive approach is a game-changer that will take your business to the next level. Additionally, it is essential to delve into the realm of cutting-edge technologies that offer unparalleled opportunities.

The key to success lies in harnessing the power of AI to streamline your operations. Ultimately, organizations must embrace this transformative technology to stay competitive. Needless to say, the future belongs to those who adapt."""

# Test 2: Human text
human_text = """I got up early and made coffee. The dog wanted out, so I let him run in the yard. Honestly, I didn't really feel like doing much today, so I just hung around and read a bit. By noon the sun was high and it got hotter than I expected.

I'm glad we took it slow for once. My sister called around three and we talked about nothing important, just random stuff like always. She's thinking about visiting next month which would be nice. The kids grow up so fast it's crazy.

I need to finish that project I've been putting off but honestly I don't feel like it right now. Maybe tomorrow I'll actually get motivated. For now I'll just relax and enjoy this beautiful day before it gets too hot outside."""

print("=" * 70)
print("TEST 1: AI TEXT DETECTION")
print("=" * 70)
r1 = detect(ai_text)
print(f"Score: {r1.score}/100 | Verdict: {r1.verdict}")
print(f"AI Model: {r1.ai_model_guess} ({r1.ai_confidence}%)")
print(f"Confidence: {r1.confidence_level}")
print(f"Flagged phrases: {len(r1.flagged_phrases)}")
print()

print("=" * 70)
print("TEST 1: HUMANIZE AI TEXT")
print("=" * 70)
result = humanize_with_scores(ai_text, contraction_rate=0.85, seed=42)
print(f"Score: {result['score_before']} -> {result['score_after']} ({result['improvement']} pts improvement)")
print(f"Verdict: {result['verdict_before']} -> {result['verdict_after']}")
print()
print("Humanized output:")
print("-" * 70)
print(result["result"])
print("-" * 70)
print()

print("=" * 70)
print("TEST 2: HUMAN TEXT (should stay low)")
print("=" * 70)
r2 = detect(human_text)
print(f"Score: {r2.score}/100 | Verdict: {r2.verdict}")
print(f"AI Model: {r2.ai_model_guess or 'None'} ({r2.ai_confidence}%)")
print(f"Confidence: {r2.confidence_level}")
print()

print("=" * 70)
print("SUMMARY")
print("=" * 70)
print(f"AI text detected: {r1.score}/100 ({r1.verdict})")
print(f"Human text detected: {r2.score}/100 ({r2.verdict})")
print(f"After humanization: {result['score_after']}/100 ({result['verdict_after']})")
print(f"Separation: {r1.score - r2.score:.1f} points")
