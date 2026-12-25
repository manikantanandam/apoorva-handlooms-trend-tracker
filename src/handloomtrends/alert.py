import os

import httpx


def format_card(summary: dict) -> str:
    lines = [f"Mangalagiri trends, 7 days to {summary['as_of']} ({summary['posts']} posts)"]
    for name, p in summary["platforms"].items():
        lines.append(f"{name}: {p['posts']} posts, {p['likes']} likes, {p['comments']} comments, {p['shares']} shares")
    for cat in ("product", "fabric", "colour", "motif"):
        top = summary["attributes"].get(cat, [])[:3]
        if top:
            lines.append(f"Top {cat}: " + ", ".join(
                f"{r['name']}" + (f" ({r['change_pct']:+d}%)" if r["change_pct"] is not None else " (new)") for r in top))
    return "\n".join(lines)


def send(text: str) -> bool:
    token, chat = os.environ.get("TELEGRAM_BOT_TOKEN"), os.environ.get("TELEGRAM_CHAT_ID")
    if not (token and chat):
        return False
    httpx.post(f"https://api.telegram.org/bot{token}/sendMessage",
               data={"chat_id": chat, "text": text}, timeout=30).raise_for_status()
    return True
