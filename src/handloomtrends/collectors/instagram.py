"""Instagram Graph API Business Discovery. Needs IG_USER_ID (the connected professional account) and IG_ACCESS_TOKEN.

Reads the public media of other Business/Creator accounts (config.INSTAGRAM_WATCHLIST): likes, comment counts and
captions. Hashtag search is not used: it needs Instagram Public Content Access, which Meta grants only after review.
Not available through this API: comment text, views and reshares. Personal accounts cannot be read.
"""
import logging
from datetime import datetime, timezone

import httpx

from ..config import INSTAGRAM_WATCHLIST
from ..models import Post

log = logging.getLogger("handloom")
API = "https://graph.facebook.com/v21.0"
MEDIA_FIELDS = "id,caption,media_type,media_url,thumbnail_url,permalink,timestamp,like_count,comments_count"
LIMIT = 50  # most recent posts per account; enough to cover 7 days for any normal posting rate


def fetch(client: httpx.Client, uid: str, token: str, username: str, since: datetime) -> list[Post]:
    fields = f"business_discovery.username({username}){{username,media.limit({LIMIT}){{{MEDIA_FIELDS}}}}}"
    r = client.get(f"{API}/{uid}", params={"fields": fields, "access_token": token})
    r.raise_for_status()
    found = r.json()["business_discovery"]
    posts = []
    for m in found.get("media", {}).get("data", []):
        posted = datetime.fromisoformat(m["timestamp"].replace("Z", "+00:00").replace("+0000", "+00:00"))
        if posted < since.astimezone(timezone.utc):
            continue
        posts.append(Post(
            platform="instagram", post_id=m["id"], url=m.get("permalink", ""),
            caption=m.get("caption", "")[:500], author=found.get("username", username),
            posted_at=posted.isoformat(), thumbnail=m.get("thumbnail_url") or m.get("media_url", ""),
            likes=int(m.get("like_count", 0)), comments=int(m.get("comments_count", 0)),
            query=f"@{username}",
        ))
    return posts


def collect(since: datetime, env) -> list[Post]:
    uid, token = env.get("IG_USER_ID"), env.get("IG_ACCESS_TOKEN")
    if not (uid and token):
        return []
    posts: list[Post] = []
    with httpx.Client(timeout=30) as c:
        for username in INSTAGRAM_WATCHLIST:
            try:
                posts += fetch(c, uid, token, username, since)
            except (httpx.HTTPStatusError, KeyError) as exc:  # not a professional account, renamed, or token expired
                log.warning("instagram @%s skipped: %s", username, exc)
    return posts
