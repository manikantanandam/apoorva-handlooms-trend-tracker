import logging
import os
from datetime import datetime

from ..models import Post
from . import facebook, instagram, youtube

log = logging.getLogger("handloom")

COLLECTORS = {"youtube": youtube.collect, "instagram": instagram.collect, "facebook": facebook.collect}


def collect_all(since: datetime, platforms: list[str] | None = None) -> list[Post]:
    """Run each platform collector; a platform without credentials or with an API error is skipped."""
    posts: list[Post] = []
    for name, fn in COLLECTORS.items():
        if platforms and name not in platforms:
            continue
        try:
            got = fn(since, os.environ)
        except Exception as exc:  # one platform failing must not lose the others
            log.warning("%s failed: %s", name, exc)
            continue
        log.info("%s: %d posts", name, len(got))
        posts += got
    return posts
