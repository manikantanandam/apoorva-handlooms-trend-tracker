"""Facebook Graph API for listed Pages (config.FACEBOOK_PAGES). Needs FB_ACCESS_TOKEN.

Facebook has no public post search. Reading Pages you don't own requires Meta's
"Page Public Content Access" feature; without it only your own Pages work.
This is the only platform that returns shares.
"""
from datetime import datetime

import httpx

from ..config import FACEBOOK_PAGES
from ..models import Post

API = "https://graph.facebook.com/v21.0"
FIELDS = ("id,message,permalink_url,created_time,full_picture,shares,"
          "reactions.summary(true).limit(0),comments.summary(true).limit(10){message}")


def collect(since: datetime, env) -> list[Post]:
    token = env.get("FB_ACCESS_TOKEN")
    if not (token and FACEBOOK_PAGES):
        return []
    posts: list[Post] = []
    with httpx.Client(timeout=30) as c:
        for page in FACEBOOK_PAGES:
            r = c.get(f"{API}/{page}/posts", params={
                "fields": FIELDS, "since": int(since.timestamp()), "limit": 50, "access_token": token})
            r.raise_for_status()
            for m in r.json().get("data", []):
                comments = m.get("comments", {})
                posts.append(Post(
                    platform="facebook", post_id=m["id"], url=m.get("permalink_url", ""),
                    caption=m.get("message", "")[:500], author=page, posted_at=m.get("created_time", ""),
                    thumbnail=m.get("full_picture", ""),
                    likes=int(m.get("reactions", {}).get("summary", {}).get("total_count", 0)),
                    comments=int(comments.get("summary", {}).get("total_count", 0)),
                    shares=int(m.get("shares", {}).get("count", 0)),
                    top_comments=" || ".join(x.get("message", "")[:200] for x in comments.get("data", [])),
                    query=page,
                ))
    return posts
