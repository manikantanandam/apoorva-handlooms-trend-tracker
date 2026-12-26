"""Tag posts with design attributes and rank designs and trends. Pure functions over journal rows."""
from datetime import date, datetime, timedelta, timezone

import re
from functools import lru_cache

import pandas as pd

from . import trends as trends_mod
from .config import (ATTRIBUTES, CATEGORY_ORDER, COLOUR_PARTS, COLOUR_WORDS, COMBOS, EXCLUDE_KEYWORDS,
                     HANDLOOM_KEYWORDS, PART_WORDS, PHRASE_STOPWORDS, PLATFORMS, RELEVANCE_KEYWORDS)

MAX_PER_POST = 3  # a post naming more values of a category (a catalogue or live-sale video) counts for none of them
W_LIKE, W_COMMENT, W_SHARE, W_VIEW = 1, 3, 5, 0.02  # a comment or share is stronger intent than a like


def engagement(df: pd.DataFrame) -> pd.Series:
    return df["likes"] * W_LIKE + df["comments"] * W_COMMENT + df["shares"] * W_SHARE + df["views"] * W_VIEW


def _norm(text: str) -> str:
    """Lowercase, without the zero-width joiners Telugu text carries (హ్యాండ్‌లూమ్ -> హ్యాండ్లూమ్)."""
    return text.lower().replace("\u200c", "").replace("\u200d", "")


@lru_cache(maxsize=None)
def _pattern(word: str) -> re.Pattern:
    # Short words ("red", "silk") must be whole words, or "tired" tags Red. They may also lead a
    # hashtag compound ("#redsaree"). Longer words are distinctive enough to match as substrings.
    # Telugu words take suffixes (చీర -> చీరలు) and regex word boundaries split them, so they match as substrings.
    if len(word) > 5 or not word.isascii():
        return re.compile(re.escape(word))
    return re.compile(rf"\b{re.escape(word)}(?:s\b|(?=sar[ei]e?)|\b)")


# "zari border" / "zari pallu" name a style, not a colour, so zari is excluded when reading the colour of a part.
_COLOUR_WORDS = {w: name for name, words in ATTRIBUTES["colour"].items() for w in words if w != "zari"}
_alt = lambda words: "|".join(sorted(map(re.escape, words), key=len, reverse=True))  # noqa: E731
# A Telugu colour may carry a suffix (ఎర్రని బోర్డర్); English words must be whole ("tired border" is not Red).
_PART_COLOUR = {
    part: re.compile(rf"(?<!\w)({_alt(_COLOUR_WORDS)})[\u0C00-\u0C7F]*\s+(?:(?:{_alt(COLOUR_WORDS)})\s+)?"
                     rf"(?:{'|'.join(w + (r'\b' if w.isascii() else '') for w in PART_WORDS[part])})")
    for part in COLOUR_PARTS}
_PHRASE = re.compile(rf"\b([a-z]{{3,}})\s+({'|'.join(COLOUR_PARTS)})\b")


def tag(text: str) -> dict[str, list[str]]:
    text = _norm(text)
    out = {cat: [name for name, words in names.items() if any(_pattern(w).search(text) for w in words)]
           for cat, names in ATTRIBUTES.items()}
    for part, rx in _PART_COLOUR.items():  # "maroon border", "yellow colour pallu"
        out[f"{part} colour"] = sorted({_COLOUR_WORDS[m.group(1)] for m in rx.finditer(text)})
    return out


def phrases(df: pd.DataFrame, top: int = 12) -> dict[str, list[dict]]:
    """What people actually write before "border", "pallu" and "body", e.g. "gap border": finds styles the tag
    dictionary does not know yet."""
    found: dict[tuple[str, str], list[float]] = {}
    for r, eng in zip(df[["title", "caption", "top_comments"]].astype(str).itertuples(index=False), df["engagement"]):
        seen = {(m.group(2), m.group(1)) for m in _PHRASE.finditer(" ".join(r).lower())
                if m.group(1) not in PHRASE_STOPWORDS}
        for key in seen:
            found.setdefault(key, []).append(eng)
    out: dict[str, list[dict]] = {part: [] for part in COLOUR_PARTS}
    for (part, word), engs in found.items():
        out[part].append({"phrase": f"{word} {part}", "posts": len(engs), "engagement": round(sum(engs))})
    for rows in out.values():
        rows.sort(key=lambda r: (r["posts"], r["engagement"]), reverse=True)
    return {part: rows[:top] for part, rows in out.items()}


def combos(cur: pd.DataFrame, prev: pd.DataFrame, top: int = 8) -> list[dict]:
    """Which values of one category go with which of another, e.g. body x border, ranked by engagement."""
    def agg(df: pd.DataFrame, a: str, b: str) -> dict[tuple[str, str], list[float]]:
        out: dict[tuple[str, str], list[float]] = {}
        for tags, eng in zip(df["tags"], df["engagement"]):
            xs, ys = tags.get(a, []), tags.get(b, [])
            if len(xs) > MAX_PER_POST or len(ys) > MAX_PER_POST:  # a catalogue post listing every style pairs nothing
                continue
            for x in xs:
                for y in ys:
                    out.setdefault((x, y), []).append(eng)
        return out

    result = []
    for a, b in COMBOS:
        c, p = agg(cur, a, b), agg(prev, a, b)
        rows = []
        for (x, y), engs in c.items():
            peng = sum(p.get((x, y), []))
            eng = sum(engs)
            rows.append({"a": x, "b": y, "posts": len(engs), "engagement": round(eng),
                         "change_pct": round((eng - peng) / peng * 100) if peng else None})
        if rows:
            rows.sort(key=lambda r: (r["engagement"], r["posts"]), reverse=True)
            result.append({"pair": f"{a} × {b}", "a": a, "b": b, "rows": rows[:top]})
    return result


def is_relevant(text: str) -> bool:
    text = _norm(text)
    return (any(k in text for k in RELEVANCE_KEYWORDS) and any(k in text for k in HANDLOOM_KEYWORDS)
            and not any(k in text for k in EXCLUDE_KEYWORDS))


def only_relevant(df: pd.DataFrame) -> pd.DataFrame:
    if df.empty:
        return df
    text = df[["title", "caption", "top_comments"]].astype(str).agg(" ".join, axis=1)
    return df[text.map(is_relevant)].reset_index(drop=True)


def prepare(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    df["engagement"] = engagement(df)
    df["tags"] = [tag(" ".join(map(str, r))) for r in
                  df[["title", "caption", "top_comments", "query"]].itertuples(index=False)]
    # Read from the thumbnail (photo.py): a separate category, so it never mixes with what the seller wrote.
    colours = df["photo_colour"] if "photo_colour" in df else pd.Series("", index=df.index)
    for tags, c in zip(df["tags"], colours.fillna("")):
        tags["photo colour"] = [c] if c else []
    # Platforms expose different metrics, so rank within a platform before mixing them.
    df["score"] = (df.groupby("platform")["engagement"].rank(pct=True) * 100).round(1)
    return df


def trends(cur: pd.DataFrame, prev: pd.DataFrame) -> dict[str, list[dict]]:
    """Engagement per category value this week vs last, with the seller who brought most of it (`lead`)."""
    def agg(df: pd.DataFrame) -> dict[tuple[str, str], list[tuple[str, float]]]:
        out: dict[tuple[str, str], list[tuple[str, float]]] = {}
        authors = df["author"].fillna("") if "author" in df else [""] * len(df)
        for tags, eng, author in zip(df["tags"], df["engagement"], authors):
            for cat, names in tags.items():
                if len(names) > MAX_PER_POST:
                    continue
                for n in names:
                    out.setdefault((cat, n), []).append((author, eng))
        return out

    c, p = agg(cur), agg(prev)
    result: dict[str, list[dict]] = {cat: [] for cat in CATEGORY_ORDER}
    for (cat, name), rows in c.items():
        eng = sum(e for _, e in rows)
        peng = sum(e for _, e in p.get((cat, name), []))
        change = round((eng - peng) / peng * 100) if peng else None  # None = new, no prior week
        by_author = pd.Series([e for _, e in rows], index=[a for a, _ in rows]).groupby(level=0).sum()
        by_author = by_author.drop("", errors="ignore")  # hashtag posts carry no author
        lead = by_author.idxmax() if len(by_author) and by_author.max() > 0 else None
        result.setdefault(cat, []).append({
            "name": name, "posts": len(rows), "engagement": round(eng), "prev_posts": len(p.get((cat, name), [])),
            "prev_engagement": round(peng), "change_pct": change, "lead": lead,
            "lead_share": round(by_author[lead] / eng * 100) if lead else None})
    for rows in result.values():
        rows.sort(key=lambda r: r["engagement"], reverse=True)
    return result


def formats(df: pd.DataFrame) -> list[dict]:
    """Which kind of post (Short, Live, Reel, Carousel...) earns the most engagement per post, per platform."""
    if df.empty or "format" not in df:
        return []
    known = df[df["format"].fillna("") != ""]  # posts journaled before formats were recorded
    rows = [{"platform": plat, "format": fmt, "posts": len(g), "engagement": round(g["engagement"].sum()),
             "avg_engagement": round(g["engagement"].mean())}
            for (plat, fmt), g in known.groupby(["platform", "format"])]
    return sorted(rows, key=lambda r: (r["platform"], -r["avg_engagement"]))


def summarize(df: pd.DataFrame, as_of: date | None = None, top: int = 24, root=trends_mod.JOURNAL) -> dict:
    """df: journal.load(14). First 7 days (by posted_at) is the current window, the 7 before it the baseline."""
    as_of = as_of or datetime.now(timezone.utc).date()
    df = prepare(only_relevant(df))
    posted = pd.to_datetime(df["posted_at"], utc=True, errors="coerce")
    cut = pd.Timestamp(as_of - timedelta(days=6), tz="UTC")
    cur, prev = df[posted >= cut], df[posted < cut]
    platforms = {}
    for name, g in cur.groupby("platform"):
        platforms[name] = {
            "posts": len(g), "views": int(g["views"].sum()), "likes": int(g["likes"].sum()),
            "comments": int(g["comments"].sum()), "shares": int(g["shares"].sum()),
            "top": _cards(g.nlargest(5, "engagement")),
        }
    return {
        "as_of": as_of.isoformat(), "window_days": 7, "posts": len(cur),
        "platforms": platforms, "expected_platforms": PLATFORMS,
        "top_designs": _cards(cur.sort_values(["score", "engagement"], ascending=False).head(top)),
        "attributes": trends(cur, prev),
        "coverage": {cat: int(sum(1 for t in cur["tags"] if t.get(cat))) for cat in CATEGORY_ORDER},
        "formats": formats(cur), "combos": combos(cur, prev), "phrases": phrases(cur),
        "search_interest": trends_mod.summarize(as_of, root),
    }


def _cards(df: pd.DataFrame) -> list[dict]:
    cols = ["platform", "url", "title", "caption", "author", "posted_at", "thumbnail", "views",
            "likes", "comments", "shares", "engagement", "score", "tags"]
    out = df[cols].to_dict("records")
    for r in out:
        r["caption"] = r["caption"][:160]
        r["engagement"] = round(r["engagement"])
        r["tags"] = [n for names in r["tags"].values() for n in names]
    return out
