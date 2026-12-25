"""Tag posts with design attributes and rank designs and trends. Pure functions over journal rows."""
from datetime import date, datetime, timedelta, timezone

import re
from functools import lru_cache

import pandas as pd

from . import trends as trends_mod
from .config import ATTRIBUTES, PLATFORMS, EXCLUDE_KEYWORDS, HANDLOOM_KEYWORDS, RELEVANCE_KEYWORDS

W_LIKE, W_COMMENT, W_SHARE, W_VIEW = 1, 3, 5, 0.02  # a comment or share is stronger intent than a like


def engagement(df: pd.DataFrame) -> pd.Series:
    return df["likes"] * W_LIKE + df["comments"] * W_COMMENT + df["shares"] * W_SHARE + df["views"] * W_VIEW


@lru_cache(maxsize=None)
def _pattern(word: str) -> re.Pattern:
    # Short words ("red", "silk") must be whole words, or "tired" tags Red. They may also lead a
    # hashtag compound ("#redsaree"). Longer words are distinctive enough to match as substrings.
    if len(word) > 5:
        return re.compile(re.escape(word))
    return re.compile(rf"\b{re.escape(word)}(?:s\b|(?=sar[ei]e?)|\b)")


def tag(text: str) -> dict[str, list[str]]:
    text = text.lower()
    out = {cat: [name for name, words in names.items() if any(_pattern(w).search(text) for w in words)]
           for cat, names in ATTRIBUTES.items()}
    return out


def is_relevant(text: str) -> bool:
    text = text.lower()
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
    # Platforms expose different metrics, so rank within a platform before mixing them.
    df["score"] = (df.groupby("platform")["engagement"].rank(pct=True) * 100).round(1)
    return df


def trends(cur: pd.DataFrame, prev: pd.DataFrame) -> dict[str, list[dict]]:
    def agg(df: pd.DataFrame) -> dict[tuple[str, str], tuple[int, float]]:
        out: dict[tuple[str, str], list[float]] = {}
        for tags, eng in zip(df["tags"], df["engagement"]):
            for cat, names in tags.items():
                for n in names:
                    out.setdefault((cat, n), []).append(eng)
        return {k: (len(v), float(sum(v))) for k, v in out.items()}

    c, p = agg(cur), agg(prev)
    result: dict[str, list[dict]] = {cat: [] for cat in ATTRIBUTES}
    for (cat, name), (n, eng) in c.items():
        pn, peng = p.get((cat, name), (0, 0.0))
        change = round((eng - peng) / peng * 100) if peng else None  # None = new, no prior week
        result[cat].append({"name": name, "posts": n, "engagement": round(eng), "prev_posts": pn,
                            "prev_engagement": round(peng), "change_pct": change})
    for rows in result.values():
        rows.sort(key=lambda r: r["engagement"], reverse=True)
    return result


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
