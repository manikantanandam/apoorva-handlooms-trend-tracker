"""Instagram Graph API. Needs IG_USER_ID (the connected professional account) and IG_ACCESS_TOKEN.

Two sources, merged by permalink:
- Business Discovery: public media of the Business/Creator accounts in config.INSTAGRAM_WATCHLIST.
- Hashtag search over config.INSTAGRAM_HASHTAGS (the app has the Instagram Public Content Access feature in
  development mode). `recent_media` only reaches back 24h, so the daily journal builds the 7-day window;
  `top_media` adds the most popular posts. At most 30 unique hashtags per rolling 7 days.
Both give likes and comment counts and captions. Not available: comment text, views and reshares.
"""
import logging
from datetime import datetime, timezone

import httpx

from ..config import INSTAGRAM_HASHTAGS, INSTAGRAM_WATCHLIST
from ..models import CAPTION_CHARS, Post

log = logging.getLogger("handloom")
API = "https://graph.facebook.com/v21.0"
MEDIA_FIELDS = "id,caption,media_type,media_url,thumbnail_url,permalink,timestamp,like_count,comments_count"
HASHTAG_FIELDS = "id,caption,media_type,media_url,permalink,timestamp,like_count,comments_count"
LIMIT = 50  # most recent posts per account; enough to cover 7 days for any normal posting rate
FORMATS = {"IMAGE": "Photo", "CAROUSEL_ALBUM": "Carousel", "VIDEO": "Reel"}  # Instagram videos are all Reels now


def fetch(client: httpx.Client, uid: str, token: str, username: str, since: datetime) -> list[Post]:
    fields = f"business_discovery.username({username}){{username,media.limit({LIMIT}){{{MEDIA_FIELDS}}}}}"
    r = client.get(f"{API}/{uid}", params={"fields": fields, "access_token": token})
    r.raise_for_status()
    found = r.json()["business_discovery"]
    posts = []
    for m in found.get("media", {}).get("data", []):
        posted = _parse_ts(m["timestamp"])
        if posted < since.astimezone(timezone.utc):
            continue
        posts.append(Post(
            platform="instagram", post_id=m["id"], url=m.get("permalink", ""),
            caption=m.get("caption", "")[:CAPTION_CHARS], author=found.get("username", username),
            posted_at=posted.isoformat(), thumbnail=m.get("thumbnail_url") or m.get("media_url", ""),
            likes=int(m.get("like_count", 0)), comments=int(m.get("comments_count", 0)),
            query=f"@{username}", format=FORMATS.get(m.get("media_type", ""), ""),
        ))
    return posts


def _why(exc: Exception) -> str:
    """Meta's own error message (never the URL, which carries the access token)."""
    if isinstance(exc, httpx.HTTPStatusError):
        try:
            err = exc.response.json()["error"]
            return f"{exc.response.status_code} {err.get('message', '')[:200]} (code {err.get('code')}/{err.get('error_subcode')})"
        except (ValueError, KeyError):
            return str(exc.response.status_code)
    return repr(exc)


def _rate_limited(exc: Exception) -> bool:
    """Meta app/user rate limits (codes 4, 17, 32, 613): every further call would fail too."""
    if isinstance(exc, httpx.HTTPStatusError):
        try:
            return exc.response.json()["error"].get("code") in (4, 17, 32, 613)
        except (ValueError, KeyError):
            return False
    return False


def _parse_ts(value: str) -> datetime:
    return datetime.fromisoformat(value.replace("Z", "+00:00").replace("+0000", "+00:00"))


def fetch_hashtag(client: httpx.Client, uid: str, token: str, tag: str, since: datetime) -> list[Post]:
    r = client.get(f"{API}/ig_hashtag_search", params={"user_id": uid, "q": tag, "access_token": token})
    r.raise_for_status()
    found = r.json().get("data") or []
    if not found:
        return []
    posts = []
    for edge in ("recent_media", "top_media"):
        r = client.get(f"{API}/{found[0]['id']}/{edge}", params={
            "user_id": uid, "fields": HASHTAG_FIELDS, "limit": LIMIT, "access_token": token})
        r.raise_for_status()
        for m in r.json().get("data", []):
            if _parse_ts(m["timestamp"]) < since.astimezone(timezone.utc):
                continue
            posts.append(Post(
                platform="instagram", post_id=m["id"], url=m.get("permalink", ""),
                caption=m.get("caption", "")[:CAPTION_CHARS], posted_at=_parse_ts(m["timestamp"]).isoformat(),
                # A hashtag video's media_url is the video file, and hashtag search gives no thumbnail for it
                thumbnail="" if m.get("media_type") == "VIDEO" else m.get("media_url", ""),
                likes=int(m.get("like_count", 0)), comments=int(m.get("comments_count", 0)), query=f"#{tag}",
                format=FORMATS.get(m.get("media_type", ""), ""),
            ))
    return posts


def collect(since: datetime, env) -> list[Post]:
    uid, token = env.get("IG_USER_ID"), env.get("IG_ACCESS_TOKEN")
    if not (uid and token):
        return []
    posts: dict[str, Post] = {}  # keyed by permalink: the same post can come from several sources
    with httpx.Client(timeout=30) as c:
        for username in INSTAGRAM_WATCHLIST:
            try:
                for p in fetch(c, uid, token, username, since):
                    posts.setdefault(p.url or p.post_id, p)
            except (httpx.HTTPStatusError, KeyError) as exc:  # not a professional account, renamed, or token expired
                log.warning("instagram @%s skipped: %s", username, _why(exc))
                if _rate_limited(exc):
                    log.warning("instagram rate limit reached; stopping Instagram for this scan")
                    return list(posts.values())
        for tag in INSTAGRAM_HASHTAGS:
            try:
                for p in fetch_hashtag(c, uid, token, tag, since):
                    posts.setdefault(p.url or p.post_id, p)
            except (httpx.HTTPStatusError, KeyError) as exc:
                log.warning("instagram #%s skipped: %s", tag, _why(exc))
                if _rate_limited(exc):
                    log.warning("instagram rate limit reached; stopping Instagram for this scan")
                    break
    return list(posts.values())


def refresh_stats(posts: list[Post], env, top: int = 20) -> list[Post]:
    """The `top` most-engaged posts with today's like and comment counts, for the pulse scan.

    Posts from a watchlist account come from one Business Discovery call per account; hashtag posts are read
    directly by media id, which Meta may refuse for other people's media, so those that fail keep their old counts
    (and are left out of the result). A rate limit stops the refresh."""
    uid, token = env.get("IG_USER_ID"), env.get("IG_ACCESS_TOKEN")
    if not (uid and token) or not posts:
        return []
    chosen = sorted(posts, key=lambda p: p.likes + 3 * p.comments, reverse=True)[:top]
    out: list[Post] = []
    longago = datetime(2000, 1, 1, tzinfo=timezone.utc)
    with httpx.Client(timeout=30) as c:
        try:
            for username in sorted({p.query[1:] for p in chosen if p.query.startswith("@")}):
                try:
                    fresh = {m.post_id: m for m in fetch(c, uid, token, username, longago)}
                except (httpx.HTTPStatusError, KeyError) as exc:
                    log.warning("instagram refresh @%s skipped: %s", username, _why(exc))
                    if _rate_limited(exc):
                        raise
                    continue
                for p in chosen:
                    if p.post_id in fresh:
                        p.likes, p.comments = fresh[p.post_id].likes, fresh[p.post_id].comments
                        out.append(p)
            for p in chosen:
                if p.query.startswith("@"):
                    continue
                try:
                    r = c.get(f"{API}/{p.post_id}", params={"fields": "like_count,comments_count", "access_token": token})
                    r.raise_for_status()
                except httpx.HTTPStatusError as exc:
                    log.warning("instagram refresh %s skipped: %s", p.post_id, _why(exc))
                    if _rate_limited(exc):
                        raise
                    continue
                m = r.json()
                p.likes, p.comments = int(m.get("like_count", p.likes)), int(m.get("comments_count", p.comments))
                out.append(p)
        except httpx.HTTPStatusError:  # rate limited: keep what was refreshed
            pass
    return out
