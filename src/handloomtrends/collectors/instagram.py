"""Instagram Graph API hashtag search. Needs IG_USER_ID (a Business/Creator account) and IG_ACCESS_TOKEN.

Limits that shape the design:
- `recent_media` only returns posts from the last 24 hours, so the daily journal builds the 7-day window.
- 30 unique hashtags per rolling 7 days.
- Hashtag media exposes like_count and comments_count, but not comment text, views or reshares.
"""
from datetime import datetime

import httpx

from ..config import HASHTAGS
from ..models import Post

API = "https://graph.facebook.com/v21.0"
FIELDS = "id,caption,media_type,media_url,thumbnail_url,permalink,timestamp,like_count,comments_count"


def collect(since: datetime, env) -> list[Post]:
    uid, token = env.get("IG_USER_ID"), env.get("IG_ACCESS_TOKEN")
    if not (uid and token):
        return []
    posts: dict[str, Post] = {}
    with httpx.Client(timeout=30) as c:
        for tag in HASHTAGS:
            r = c.get(f"{API}/ig_hashtag_search", params={"user_id": uid, "q": tag, "access_token": token})
            r.raise_for_status()
            data = r.json().get("data") or []
            if not data:
                continue
            for edge in ("recent_media", "top_media"):
                r = c.get(f"{API}/{data[0]['id']}/{edge}",
                          params={"user_id": uid, "fields": FIELDS, "limit": 50, "access_token": token})
                r.raise_for_status()
                for m in r.json().get("data", []):
                    if m["id"] in posts or m.get("timestamp", "") < since.strftime("%Y-%m-%d"):
                        continue
                    posts[m["id"]] = Post(
                        platform="instagram", post_id=m["id"], url=m.get("permalink", ""),
                        caption=m.get("caption", "")[:500], posted_at=m.get("timestamp", ""),
                        thumbnail=m.get("thumbnail_url") or m.get("media_url", ""),
                        likes=int(m.get("like_count", 0)), comments=int(m.get("comments_count", 0)),
                        query=f"#{tag}",
                    )
    return list(posts.values())
