import os
import time

import httpx

WARN_DAYS = 14  # start warning this long before the Instagram token stops working


def format_card(summary: dict) -> str:
    lines = [f"Mangalagiri trends, 7 days to {summary['as_of']} ({summary['posts']} posts)"]
    for name, p in summary["platforms"].items():
        lines.append(f"{name}: {p['posts']} posts, {p['likes']} likes, {p['comments']} comments, {p['shares']} shares")
    for cat in ("fabric", "colour", "body", "border", "pallu"):
        top = summary["attributes"].get(cat, [])[:3]
        if top:
            lines.append(f"Top {cat}: " + ", ".join(
                f"{r['name']}" + (f" ({r['change_pct']:+d}%)" if r["change_pct"] is not None else " (new)") for r in top))
    return "\n".join(lines)


def instagram_token_warning(env, client: httpx.Client | None = None, now: float | None = None) -> str | None:
    """A line to add to the alert when the Instagram token is invalid or close to expiring, else None.

    Meta's debug_token accepts the token of an app developer for both parameters, so no app secret is needed.
    A failed check (network, Meta outage) returns None: a missing reminder is better than a false alarm.
    """
    token = env.get("IG_ACCESS_TOKEN")
    if not token:
        return None
    client = client or httpx.Client(timeout=30)
    try:
        r = client.get("https://graph.facebook.com/v21.0/debug_token",
                       params={"input_token": token, "access_token": token})
        body = r.json()
    except (httpx.HTTPError, ValueError):
        return None
    invalid = ("Instagram token is INVALID or expired: Instagram data is not being collected. "
               "Generate a new one.")
    if body.get("error", {}).get("code") == 190:  # a fully expired token is rejected before it can be debugged
        return invalid
    data = body.get("data")
    if data is None:
        return None
    if not data.get("is_valid", False):
        return invalid
    expiries = [data[k] for k in ("expires_at", "data_access_expires_at") if data.get(k)]  # 0 = never
    if not expiries:
        return None
    days = int((min(expiries) - (now or time.time())) // 86400)
    if days <= WARN_DAYS:
        return (f"Instagram token expires in {days} days: generate and extend a new one "
                "(Graph API Explorer, then Extend Access Token) and update the IG_ACCESS_TOKEN secret.")
    return None


def _post(method: str, tries: int = 4, **kwargs) -> None:
    """One Bot API call, retried with a growing pause on network errors, 429s and 5xx (a report is up to 7 sends)."""
    token = os.environ["TELEGRAM_BOT_TOKEN"]
    for attempt in range(tries):
        try:
            r = httpx.post(f"https://api.telegram.org/bot{token}/{method}", timeout=60, **kwargs)
            if r.status_code != 429 and r.status_code < 500:
                r.raise_for_status()
                time.sleep(1)  # Telegram throttles a chat to about one message a second
                return
            wait = r.json().get("parameters", {}).get("retry_after", 2 ** attempt) if r.status_code == 429 else 2 ** attempt
        except httpx.TransportError:
            wait = 2 ** attempt
        if attempt == tries - 1:
            raise RuntimeError(f"Telegram {method} failed after {tries} tries")
        time.sleep(wait)


def send(text: str, html: bool = False) -> bool:
    if not (os.environ.get("TELEGRAM_BOT_TOKEN") and os.environ.get("TELEGRAM_CHAT_ID")):
        return False
    _post("sendMessage", data={"chat_id": os.environ["TELEGRAM_CHAT_ID"], "text": text[:4096],
                               **({"parse_mode": "HTML", "disable_web_page_preview": True} if html else {})})
    return True


def send_photo(png: bytes, caption: str) -> bool:
    """Send the card image with an HTML caption (Bot API sendPhoto, multipart upload)."""
    if not (os.environ.get("TELEGRAM_BOT_TOKEN") and os.environ.get("TELEGRAM_CHAT_ID")):
        return False
    _post("sendPhoto", data={"chat_id": os.environ["TELEGRAM_CHAT_ID"], "caption": caption, "parse_mode": "HTML"},
          files={"photo": ("card.png", png, "image/png")})
    return True
