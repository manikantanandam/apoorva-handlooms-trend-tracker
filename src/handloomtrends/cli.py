import logging
import os
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

import typer

from . import alert as alert_mod, analysis, journal, trends
from .collectors import collect_all
from .site import build

app = typer.Typer(no_args_is_help=True, help="Handloom saree trend scanner")
logging.basicConfig(level=logging.INFO, format="%(message)s")


@app.command()
def scan(platform: list[str] = typer.Option(None, help="Limit to youtube, instagram or facebook"),
         days: int = 7):
    """Collect the last `days` of posts and log today's snapshot to journal/days/."""
    now = datetime.now(timezone.utc)
    posts = collect_all(now - timedelta(days=days), platform)
    path = journal.save(posts, now.date())
    typer.echo(f"{len(posts)} posts -> {path}")
    if not platform:  # Google Trends is its own source, skipped when scanning a single platform
        t = trends.fetch()
        if len(t):
            typer.echo(f"{t['keyword'].nunique()} search terms -> {trends.save(t, now.date())}")


@app.command()
def report(as_of: str = typer.Option(None, help="YYYY-MM-DD, default today")):
    """Print the 7-day summary card."""
    day = date.fromisoformat(as_of) if as_of else None
    typer.echo(alert_mod.format_card(analysis.summarize(journal.load(14, day), day)))


@app.command()
def alert(dry_run: bool = False):
    """Send the summary card to Telegram (skipped without TELEGRAM_BOT_TOKEN and TELEGRAM_CHAT_ID)."""
    card = alert_mod.format_card(analysis.summarize(journal.load(14)))
    warning = alert_mod.instagram_token_warning(os.environ)
    if warning:
        card += f"\n\n⚠️ {warning}"
    if dry_run:
        typer.echo(card)
    elif not alert_mod.send(card):
        typer.echo("No Telegram secrets; skipped")


@app.command()
def site(out: Path = Path("site")):
    """Build the dashboard into `out`."""
    s = build(out)
    typer.echo(f"{s['posts']} posts -> {out}")
