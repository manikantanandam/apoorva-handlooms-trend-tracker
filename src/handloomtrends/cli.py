import logging
import os
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

import typer

from . import alert as alert_mod, analysis, card, history, journal, period as period_mod, photo, trends
from .collectors import collect_all, instagram, youtube
from .models import Post
from .site import HISTORY_DAYS, build

app = typer.Typer(no_args_is_help=True, help="Handloom saree trend scanner")
logging.basicConfig(level=logging.INFO, format="%(message)s")


@app.command()
def scan(platform: list[str] = typer.Option(None, help="Limit to youtube, instagram or facebook"),
         days: int = 7,
         pulse: bool = typer.Option(False, help="Light 3-hourly scan: new posts of the last 3h, fresh YouTube counts")):
    """Collect the last `days` of posts and log today's snapshot to journal/days/."""
    now = datetime.now(timezone.utc)
    if pulse:
        posts = collect_all(now - timedelta(hours=3), platform, pulse=True)
        known = journal.load(days)
        for name, module in (("youtube", youtube), ("instagram", instagram)):
            if not platform or name in platform:
                rows = known[known["platform"] == name].to_dict("records")
                posts += module.refresh_stats([Post(**r) for r in rows], os.environ)
        photo.fill(posts, known)
        path = journal.save(posts, now.date())
        journal.snapshot(posts, now)
        typer.echo(f"pulse: {len(posts)} posts -> {path}")
        return
    posts = photo.fill(collect_all(now - timedelta(days=days), platform), journal.load(days))
    path = journal.save(posts, now.date())
    journal.snapshot(posts, now)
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
def alert(dry_run: bool = False, png: Path = typer.Option(None, help="Save the card image here instead of sending"),
          hours: int = typer.Option(3, help="Length of the period report window")):
    """Send the summary card image to Telegram, as text when Chrome is missing (skipped without the Telegram secrets)."""
    summary = analysis.summarize(journal.load(14))
    period = period_mod.summarize(journal.load(14), journal.history(), hours)
    warning = alert_mod.instagram_token_warning(os.environ)
    if dry_run or png:
        typer.echo(alert_mod.format_card(summary) + (f"\n\n⚠️ {warning}" if warning else ""))
        if png:
            for i, (image, _) in enumerate(card.card_pngs(summary, warning)):
                path = png.with_name(f"{png.stem}-{i + 1}{png.suffix}")
                path.write_bytes(image)
                typer.echo(f"card image -> {path}")
            for i, (image, _) in enumerate(card.history_pngs(history.summarize(journal.load(HISTORY_DAYS), journal.history()))):
                path = png.with_name(f"{png.stem}-history{i + 1}{png.suffix}")
                path.write_bytes(image)
                typer.echo(f"history image -> {path}")
            if made := card.period_png(period):
                path = png.with_name(f"{png.stem}-period{png.suffix}")
                path.write_bytes(made[0])
                typer.echo(f"period image -> {path}")
        return
    images = card.card_pngs(summary, warning)
    if images:  # the period report first (what just happened), then the point-in-time 7-day view
        if made := card.period_png(period):
            alert_mod.send_photo(*made)
            if text := card.period_text(period):
                alert_mod.send(text, html=True)
        sent = all([alert_mod.send_photo(png, cap) for png, cap in images])
        for png, cap in card.history_pngs(history.summarize(journal.load(HISTORY_DAYS), journal.history())):
            alert_mod.send_photo(png, cap)
        if text := card.top_text(summary):
            alert_mod.send(text, html=True)
    else:
        sent = alert_mod.send(alert_mod.format_card(summary) + (f"\n\n⚠️ {warning}" if warning else ""))
    if not sent:
        typer.echo("No Telegram secrets; skipped")


@app.command()
def site(out: Path = Path("site")):
    """Build the dashboard into `out`."""
    s = build(out)
    typer.echo(f"{s['posts']} posts -> {out}")
