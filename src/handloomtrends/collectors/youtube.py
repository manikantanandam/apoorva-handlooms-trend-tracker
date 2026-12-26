"""YouTube Data API v3. Needs YOUTUBE_API_KEY. Gives views, likes, comment counts and comment text; no shares.

Quota: each search costs 100 units of the 10,000 daily free quota.
"""
import re
from datetime import datetime, timezone

import httpx

from ..config import YOUTUBE_QUERIES
from ..models import CAPTION_CHARS, Post

API = "https://www.googleapis.com/youtube/v3"
COMMENT_VIDEOS = 60  # read comments (buyer questions) for the most-engaged videos; 1 quota unit each
SHORT_SECONDS = 180  # Shorts can be up to 3 minutes; the API has no Shorts flag, so length decides
_DURATION = re.compile(r"P(?:(\d+)D)?T?(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?")


def _format(video: dict) -> str:
    """Live (a live stream, e.g. a live sale, now or recorded), Short, or Video."""
    if "liveStreamingDetails" in video:
        return "Live"
    d, h, m, s = (int(x or 0) for x in _DURATION.match(video.get("contentDetails", {}).get("duration", "")).groups())
    seconds = ((d * 24 + h) * 60 + m) * 60 + s
    return "Short" if 0 < seconds <= SHORT_SECONDS else "Video"


def _get(client: httpx.Client, path: str, **params) -> dict:
    r = client.get(f"{API}/{path}", params=params, timeout=30)
    r.raise_for_status()
    return r.json()


def collect(since: datetime, env, queries: list[str] | None = None) -> list[Post]:
    key = env.get("YOUTUBE_API_KEY")
    if not key:
        return []
    after = since.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    found: dict[str, str] = {}  # video id -> query
    with httpx.Client() as c:
        for q in queries or YOUTUBE_QUERIES:
            data = _get(c, "search", key=key, q=q, part="id", type="video", order="viewCount",
                        publishedAfter=after, maxResults=50, regionCode="IN")
            for item in data.get("items", []):
                found.setdefault(item["id"]["videoId"], q)
        posts: list[Post] = []
        ids = list(found)
        for i in range(0, len(ids), 50):
            data = _get(c, "videos", key=key, part="snippet,statistics,contentDetails,liveStreamingDetails",
                        id=",".join(ids[i:i + 50]))
            for v in data.get("items", []):
                s, st = v["snippet"], v.get("statistics", {})
                thumbs = s.get("thumbnails", {})
                posts.append(Post(
                    platform="youtube", post_id=v["id"], url=f"https://www.youtube.com/watch?v={v['id']}",
                    title=s.get("title", ""), caption=s.get("description", "")[:CAPTION_CHARS],
                    author=s.get("channelTitle", ""), posted_at=s.get("publishedAt", ""),
                    thumbnail=(thumbs.get("medium") or thumbs.get("default") or {}).get("url", ""),
                    views=int(st.get("viewCount", 0)), likes=int(st.get("likeCount", 0)),
                    comments=int(st.get("commentCount", 0)), query=found[v["id"]], format=_format(v),
                ))
        for p in sorted(posts, key=lambda p: p.likes + 3 * p.comments, reverse=True)[:COMMENT_VIDEOS]:
            try:
                data = _get(c, "commentThreads", key=key, part="snippet", videoId=p.post_id,
                            order="relevance", maxResults=20, textFormat="plainText")
            except httpx.HTTPStatusError:  # comments disabled on the video
                continue
            p.top_comments = " || ".join(
                i["snippet"]["topLevelComment"]["snippet"]["textDisplay"][:200] for i in data.get("items", []))
    return posts


def refresh_stats(posts: list[Post], env) -> list[Post]:
    """The same posts with today's views, likes and comment counts (1 quota unit per 50 videos)."""
    key = env.get("YOUTUBE_API_KEY")
    if not key or not posts:
        return []
    by_id = {p.post_id: p for p in posts}
    ids = list(by_id)
    with httpx.Client() as c:
        for i in range(0, len(ids), 50):
            for v in _get(c, "videos", key=key, part="statistics", id=",".join(ids[i:i + 50])).get("items", []):
                st, p = v.get("statistics", {}), by_id[v["id"]]
                p.views, p.likes, p.comments = (int(st.get(k, 0)) for k in ("viewCount", "likeCount", "commentCount"))
    return list(by_id.values())
