"""The main colour of a post's photo, for the many posts whose text names no colour.

The thumbnail's centre (where the saree usually is) is reduced to 64x64 and every pixel is named by hue, saturation
and brightness. Skin tones are ignored, and white, grey and black (often the background) count only when they fill most of it."""
import colorsys
import io
import logging
from concurrent.futures import ThreadPoolExecutor

import httpx
import pandas as pd
from PIL import Image, UnidentifiedImageError

from .models import Post

log = logging.getLogger("handloom")
NEUTRALS = ("White", "Grey", "Black")  # often the background, studio or letterboxing
NEUTRAL_SHARE = 0.6  # a neutral wins only when it covers this much of the non-skin pixels
WORKERS = 8


def name(r: int, g: int, b: int) -> str | None:
    """The colour name of one pixel (as in config.ATTRIBUTES["colour"]), None for skin tones."""
    h, s, v = colorsys.rgb_to_hsv(r / 255, g / 255, b / 255)
    h *= 360
    if v < 0.2:
        return "Black"
    if s < 0.15:
        return "White" if v > 0.8 else "Grey"
    if 5 <= h < 35 and 0.15 <= s < 0.6 and v > 0.35:
        return None
    for top, colour in ((12, "Red"), (38, "Orange"), (65, "Yellow"), (170, "Green"), (255, "Blue"),
                        (290, "Purple"), (340, "Pink")):
        if h < top:
            return colour
    return "Red"


def dominant(image: Image.Image) -> str:
    w, h = image.size
    crop = image.convert("RGB").crop((w // 4, h // 5, w * 3 // 4, h * 4 // 5)).resize((64, 64))
    counts = pd.Series([name(*px) for px in crop.get_flattened_data()]).value_counts()
    if counts.empty:
        return ""
    colours = counts.drop(list(NEUTRALS), errors="ignore")
    if colours.empty or (counts.index[0] in NEUTRALS and counts.iloc[0] / counts.sum() >= NEUTRAL_SHARE):
        return counts.index[0]
    return colours.index[0]


def colour(client: httpx.Client, url: str) -> str:
    if not url:
        return ""
    try:
        with client.stream("GET", url) as r:
            r.raise_for_status()
            if not r.headers.get("content-type", "").startswith("image/"):  # never download a video
                return ""
            return dominant(Image.open(io.BytesIO(r.read())))
    except (httpx.HTTPError, UnidentifiedImageError, OSError) as exc:  # expired link, or a video instead of an image
        log.debug("photo colour skipped for %s: %s", url[:60], exc)
        return ""


def fill(posts: list[Post], known: pd.DataFrame) -> list[Post]:
    """Set photo_colour on every post: from the journal when already read, else from the thumbnail."""
    seen = {}
    if len(known) and "photo_colour" in known:
        seen = {(p, i): c for p, i, c in known[["platform", "post_id", "photo_colour"]].itertuples(index=False) if c}
    todo = []
    for p in posts:
        p.photo_colour = p.photo_colour or seen.get((p.platform, p.post_id), "")
        if not p.photo_colour:
            todo.append(p)
    with httpx.Client(timeout=15, follow_redirects=True) as c, ThreadPoolExecutor(WORKERS) as pool:
        for p, found in zip(todo, pool.map(lambda p: colour(c, p.thumbnail), todo)):
            p.photo_colour = found
    log.info("photo colour: %d read, %d already known", len(todo), len(posts) - len(todo))
    return posts
