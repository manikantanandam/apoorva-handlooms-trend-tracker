import logging
import os
from datetime import datetime

from ..config import PULSE_YOUTUBE_QUERIES
from ..models import Post
from ..analysis import is_relevant
from . import facebook, instagram, youtube

log = logging.getLogger("handloom")

COLLECTORS = {"youtube": youtube.collect, "instagram": instagram.collect, "facebook": facebook.collect}


def collect_all(since: datetime, platforms: list[str] | None = None, pulse: bool = False) -> list[Post]:
    """Run each platform collector; a platform without credentials or with an API error is skipped."""
    posts: list[Post] = []
    for name, fn in COLLECTORS.items():
        if platforms and name not in platforms:
            continue
        try:
            got = fn(since, os.environ, queries=PULSE_YOUTUBE_QUERIES) if pulse and name == "youtube" else fn(since, os.environ)
        except Exception as exc:  # one platform failing must not lose the others
            log.warning("%s failed: %s", name, exc)
            continue
        got = [p for p in got if is_relevant(" ".join([p.title, p.caption, p.top_comments]))]
        log.info("%s: %d Mangalagiri handloom posts", name, len(got))
        posts += got
    return posts
