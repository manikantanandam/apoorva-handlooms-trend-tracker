"""What happened in one time window (default the last 3 hours): new posts and count growth, rebuilt from the
append-only journal/snapshots/ history. The 7-day summary in analysis.py is the point-in-time view."""
from collections import Counter
from datetime import datetime, timedelta, timezone

import pandas as pd

from . import analysis, journal

COUNTS = ["views", "likes", "comments", "shares"]
KEY = ["platform", "post_id"]


def _latest(h: pd.DataFrame, at: pd.Timestamp) -> pd.DataFrame:
    """Each post's last snapshot taken at or before `at`."""
    return h[h["scanned_at"] <= at].drop_duplicates(KEY, keep="last").set_index(KEY)[COUNTS]


def summarize(posts: pd.DataFrame, hist: pd.DataFrame, hours: int = 3, now: datetime | None = None, top: int = 5) -> dict:
    """posts: journal.load(14); hist: journal.history(). The window ends at the newest scan up to `now`."""
    now = now or datetime.now(timezone.utc)
    h = hist.copy()
    h["scanned_at"] = pd.to_datetime(h["scanned_at"], utc=True, errors="coerce")
    h = h[h["scanned_at"] <= pd.Timestamp(now)].sort_values("scanned_at", kind="stable")
    empty = {"hours": hours, "scans": 0, "new_count": 0, "new_posts": [], "risers": [], "delta": dict.fromkeys(COUNTS, 0),
             "platforms": {}, "new_tags": [], "start": None, "end": None}
    if h.empty:
        return empty
    end = h["scanned_at"].max()
    start = end - pd.Timedelta(hours=hours)
    scans = int(h[h["scanned_at"] > start]["scanned_at"].nunique())
    posts = analysis.prepare(analysis.only_relevant(posts))
    if posts.empty:
        return {**empty, "scans": scans, "start": start.isoformat(), "end": end.isoformat()}
    posted = pd.to_datetime(posts["posted_at"], utc=True, errors="coerce")
    posts = posts.assign(is_new=(posted > start) & (posted <= end)).set_index(KEY)
    before, after = _latest(h, start), _latest(h, end)
    cur = posts.join(after.add_suffix("_now"), how="inner")
    base = before.reindex(cur.index)
    for c in COUNTS:  # a post first seen inside the window grew by everything it has; one with no earlier reading is unknown
        was = base[c].where(base[c].notna(), 0).where(base[c].notna() | cur["is_new"], float("nan"))
        cur[f"d_{c}"] = (cur[f"{c}_now"] - was).clip(lower=0)
    deltas = cur[[f"d_{c}" for c in COUNTS]].fillna(0)
    cur["d_engagement"] = deltas["d_likes"] * analysis.W_LIKE + deltas["d_comments"] * analysis.W_COMMENT + \
        deltas["d_shares"] * analysis.W_SHARE + deltas["d_views"] * analysis.W_VIEW
    cur = cur.reset_index()
    new = cur[cur["is_new"]]
    platforms = {}
    for name, g in cur.groupby("platform"):
        platforms[name] = {"new": int(g["is_new"].sum()), **{c: int(g[f"d_{c}"].fillna(0).sum()) for c in COUNTS}}
    tags = Counter(n for t in new["tags"] for names in t.values() for n in names)

    def card(r) -> dict:
        return {"platform": r["platform"], "url": r["url"], "title": r["title"], "caption": r["caption"][:160],
                "author": r["author"], "thumbnail": r["thumbnail"], "posted_at": r["posted_at"], "is_new": bool(r["is_new"]),
                "tags": [n for names in r["tags"].values() for n in names],
                **{c: int(r[f"{c}_now"]) for c in COUNTS},
                **{f"d_{c}": int(r[f"d_{c}"]) if r[f"d_{c}"] == r[f"d_{c}"] else 0 for c in COUNTS},
                "d_engagement": round(float(r["d_engagement"]))}

    risers = cur[(~cur["is_new"]) & (cur["d_engagement"] > 0)].nlargest(top, "d_engagement")
    return {"hours": hours, "start": start.isoformat(), "end": end.isoformat(), "scans": scans,
            "new_count": len(new), "delta": {c: int(cur[f"d_{c}"].fillna(0).sum()) for c in COUNTS},
            "platforms": platforms, "new_tags": tags.most_common(8),
            "new_posts": [card(r) for _, r in new.nlargest(8, "engagement").iterrows()],
            "risers": [card(r) for _, r in risers.iterrows()]}
