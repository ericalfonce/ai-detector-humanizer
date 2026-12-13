import json

import click

from core.detector import detect
from core.humanizer import humanize, humanize_with_scores
from core.grammar import check_grammar, auto_correct, get_grammar_summary


def _read_text(text, file):
    if file:
        with open(file, "r", encoding="utf-8") as fh:
            return fh.read()
    if text is None:
        raise click.UsageError("Provide TEXT or --file")
    return text


@click.group()
def cli():
    """AI-text detector + humanizer tool."""


@cli.command()
@click.argument("text", required=False)
@click.option("--file", type=click.Path(exists=True, dir_okay=False))
@click.option("--json", "as_json", is_flag=True, help="Output JSON.")
def detect_cmd(text, file, as_json):
    """Detect AI-likeness of TEXT (or --file)."""
    content = _read_text(text, file)
    result = detect(content)
    if as_json:
        click.echo(json.dumps({
            "score": result.score,
            "verdict": result.verdict,
            "signals": result.signals,
            "flagged_phrases": result.flagged_phrases,
            "ai_model_guess": result.ai_model_guess,
            "ai_confidence": result.ai_confidence,
            "checked_with": result.checked_with,
        }, indent=2))
    else:
        click.echo(f"Score: {result.score}/100  Verdict: {result.verdict}")
        if result.ai_model_guess and result.ai_model_guess != "Unknown":
            click.echo(f"Likely AI: {result.ai_model_guess} ({result.ai_confidence}% confidence)")
        for sig, val in result.signals.items():
            click.echo(f"  {sig}: {val}")
        if result.flagged_phrases:
            click.echo("Flagged phrases:")
            for fp in result.flagged_phrases:
                click.echo(f"  - {fp['phrase']} (x{fp['count']})")
        click.echo(f"\nChecked with: {result.checked_with}")


@cli.command()
@click.argument("text", required=False)
@click.option("--file", type=click.Path(exists=True, dir_okay=False))
@click.option("--out", type=click.Path(dir_okay=False), help="Write result to file.")
@click.option("--contraction-rate", default=0.7, show_default=True, type=float)
def humanize_cmd(text, file, out, contraction_rate):
    """Humanize TEXT (or --file)."""
    content = _read_text(text, file)
    data = humanize_with_scores(content, contraction_rate=contraction_rate)
    result_text = data["result"]
    if out:
        with open(out, "w", encoding="utf-8") as fh:
            fh.write(result_text)
        click.echo(
            f"Wrote to {out} (score {data['score_before']} -> {data['score_after']})"
        )
    else:
        click.echo(result_text)
        click.echo(
            f"\n---\nScore: {data['score_before']} -> {data['score_after']}",
            err=True,
        )


@cli.command()
@click.argument("text", required=False)
@click.option("--file", type=click.Path(exists=True, dir_okay=False))
@click.option("--json", "as_json", is_flag=True, help="Output JSON.")
def grammar_cmd(text, file, as_json):
    """Check grammar of TEXT (or --file)."""
    content = _read_text(text, file)
    result = check_grammar(content)
    if as_json:
        click.echo(json.dumps({
            "score": result.score,
            "issues": [
                {
                    "type": issue.type,
                    "message": issue.message,
                    "suggestion": issue.suggestion,
                    "original": issue.original,
                    "category": issue.category,
                }
                for issue in result.issues
            ],
            "corrections": result.corrections,
            "stats": result.stats,
        }, indent=2))
    else:
        click.echo(get_grammar_summary(result))


@cli.command()
@click.argument("text", required=False)
@click.option("--file", type=click.Path(exists=True, dir_okay=False))
@click.option("--out", type=click.Path(dir_okay=False), help="Write result to file.")
@click.option("--json", "as_json", is_flag=True, help="Output JSON.")
def fix_grammar_cmd(text, file, out, as_json):
    """Auto-fix grammar errors in TEXT (or --file)."""
    content = _read_text(text, file)
    corrected, result = auto_correct(content)
    if out:
        with open(out, "w", encoding="utf-8") as fh:
            fh.write(corrected)
        click.echo(f"Wrote corrected text to {out}")
        click.echo(f"Grammar score: {result.score}/100 ({result.stats['total_issues']} issues fixed)")
    elif as_json:
        click.echo(json.dumps({
            "original": content,
            "corrected": corrected,
            "score": result.score,
            "issues_fixed": result.stats['total_issues'],
            "stats": result.stats,
        }, indent=2))
    else:
        click.echo(corrected)
        click.echo(f"\n---\nGrammar score: {result.score}/100 ({result.stats['total_issues']} issues fixed)", err=True)


if __name__ == "__main__":
    cli()
