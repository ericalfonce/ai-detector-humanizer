from core.detector import detect
from core.humanizer import humanize_with_scores

# Typical AI-generated business/essay text with many clichés
ai_text = """In today's fast-paced digital age, it is important to note that artificial intelligence is revolutionizing the way we work. Furthermore, a myriad of industries are leveraging robust and seamless solutions to enhance their workflows. Moreover, AI plays a crucial role in navigating the landscape of modern technology.

It cannot be overstated that the power of technology is unlocking the potential of innovative solutions. In conclusion, this comprehensive approach is a game-changer that will take your business to the next level. Additionally, it is essential to delve into the realm of cutting-edge technologies that offer unparalleled opportunities.

The key to success lies in harnessing the power of AI to streamline your operations. Ultimately, organizations must embrace this transformative technology to stay competitive. Needless to say, the future belongs to those who adapt."""

print("=" * 60)
print("BEFORE (AI text with clichés)")
print("=" * 60)
before = detect(ai_text)
print(f"Score: {before.score}/100 - {before.verdict}")
print(f"AI Model: {before.ai_model_guess} ({before.ai_confidence}%)")
print(f"Flagged phrases: {len(before.flagged_phrases)}")
for fp in before.flagged_phrases[:5]:
    print(f"  - {fp['phrase']} (x{fp['count']})")
print()

data = humanize_with_scores(ai_text, contraction_rate=0.85, seed=42)

print("=" * 60)
print("AFTER HUMANIZE")
print("=" * 60)
print(f"Score: {data['score_before']} -> {data['score_after']}/100")
print(f"Improvement: {data['score_before'] - data['score_after']:.1f} points lower")
print()
print("Humanized text:")
print("-" * 60)
print(data["result"])
print("-" * 60)
print()
print("What changed:")
print("- 'In today's fast-paced digital age' -> 'these days'")
print("- 'it is important to note' -> 'look,'")
print("- 'a myriad of' -> 'tons of'")
print("- 'leveraging robust and seamless' -> 'using solid and smooth'")
print("- 'plays a crucial role' -> 'really matters'")
print("- 'It cannot be overstated' -> 'seriously'")
print("- 'game-changer' -> 'big shift'")
print("- 'delve into' -> 'dig into'")
print("- 'unparalleled' -> 'one-of-a-kind'")
print("- Contractions added: 'don't', 'it's', etc.")
