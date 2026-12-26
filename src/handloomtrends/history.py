"""Time series for the History page: new posts per 3-hour slot and per day (by posted_at, so they go back as far as
the journal's posts), growth between consecutive scans of a platform (from journal/snapshots/), the hours of the day
posts do well at, and how each style's post count moves day by day. All times are IST, the audience's clock."""
from datetime import datetime, timedelta, timezone

import pandas as pd

from . import analysis

IST = timezone(timedelta(hours=5, minutes=30))
KEY = ["platform", "post_id"]
COUNTS = ["views", "likes", "comments", "shares"]
TOP_STYLES = 5


def _range(index: pd.DatetimeIndex, freq: str) -> pd.DatetimeIndex:
    return pd.date_range(index.min(), index.max(), freq=freq) if len(index) else index


def _series(df: pd.DataFrame, bucket: pd.Series, freq: str) -> list[dict]:
    """Posts and engagement per platform for every bucket from first to last, empty buckets included."""
    if df.empty:
        return []
    g = df.assign(bucket=bucket).groupby(["bucket", "platform"]).agg(posts=("post_id", "size"), engagement=("engagement", "sum"))
    out = []
    for b in _range(pd.DatetimeIndex(g.index.get_level_values(0).unique()), freq):
        rows = g.loc[b] if b in g.index.get_level_values(0) else g.iloc[0:0]
        out.append({"t": b.isoformat(), "posts": {p: int(r["posts"]) for p, r in rows.iterrows()},
                    "engagement": {p: round(float(r["engagement"])) for p, r in rows.iterrows()}})
    return out


def _growth(posts: pd.DataFrame, hist: pd.DataFrame) -> tuple[list[dict], list[dict]]:
    """Per platform, what the posts seen in two consecutive scans gained between them."""
    h = hist.copy()
    h["scanned_at"] = pd.to_datetime(h["scanned_at"], utc=True, errors="coerce")
    keys = set(zip(posts["platform"], posts["post_id"]))
    h = h[[k in keys for k in zip(h["platform"], h["post_id"])]].sort_values("scanned_at", kind="stable")
    growth, scans = [], []
    for platform, g in h.groupby("platform"):
        times = sorted(g["scanned_at"].unique())
        snaps = {t: g[g["scanned_at"] == t].drop_duplicates(KEY, keep="last").set_index(KEY)[COUNTS] for t in times}
        for i, t in enumerate(times):
            scans.append({"t": pd.Timestamp(t).tz_convert(IST).isoformat(), "platform": platform, "posts": len(snaps[t])})
            if not i:
                continue
            prev, cur = snaps[times[i - 1]], snaps[t]
            both = cur.index.intersection(prev.index)
            d = (cur.loc[both] - prev.loc[both]).clip(lower=0).sum()
            eng = d["likes"] * analysis.W_LIKE + d["comments"] * analysis.W_COMMENT + d["shares"] * analysis.W_SHARE \
                + d["views"] * analysis.W_VIEW
            growth.append({"t": pd.Timestamp(t).tz_convert(IST).isoformat(), "since": pd.Timestamp(times[i - 1]).tz_convert(IST).isoformat(),
                           "platform": platform, "posts": len(both), "likes": int(d["likes"]), "comments": int(d["comments"]),
                           "views": int(d["views"]), "engagement": round(float(eng))})
    return sorted(growth, key=lambda r: r["t"]), sorted(scans, key=lambda r: r["t"])


def summarize(posts: pd.DataFrame, hist: pd.DataFrame) -> dict:
    """posts: journal.load(n) for a long n; hist: journal.history()."""
    posts = analysis.prepare(analysis.only_relevant(posts))
    posted = pd.to_datetime(posts["posted_at"], utc=True, errors="coerce").dt.tz_convert(IST) if len(posts) else pd.Series(dtype="datetime64[ns, Asia/Kolkata]")
    posts = posts[posted.notna()]
    posted = posted[posted.notna()]
    growth, scans = _growth(posts, hist) if len(hist) else ([], [])
    hours = [{"hour": h, "posts": 0, "avg_engagement": 0} for h in range(24)]
    for h, g in posts.groupby(posted.dt.hour):
        hours[int(h)] = {"hour": int(h), "posts": len(g), "avg_engagement": round(float(g["engagement"].mean()))}
    styles: dict[str, dict[str, list[int]]] = {}
    days = pd.date_range(posted.dt.floor("D").min(), posted.dt.floor("D").max(), freq="D") if len(posts) else []
    if len(posts):
        day_of = posted.dt.floor("D")
        rows = [(cat, name, d) for tags, d in zip(posts["tags"], day_of) for cat, names in tags.items() for name in names]
        t = pd.DataFrame(rows, columns=["cat", "name", "day"])
        eng = pd.DataFrame([(cat, name, e) for tags, e in zip(posts["tags"], posts["engagement"])
                            for cat, names in tags.items() for name in names], columns=["cat", "name", "eng"])
        for cat in analysis.CATEGORY_ORDER:
            top = eng[eng["cat"] == cat].groupby("name")["eng"].sum().nlargest(TOP_STYLES).index
            if len(top):
                counts = t[t["cat"] == cat].groupby(["name", "day"]).size()
                styles[cat] = {n: [int(counts.get((n, d), 0)) for d in days] for n in top}
    return {"generated_at": datetime.now(timezone.utc).isoformat(timespec="minutes"),
            "new_by_slot": _series(posts, posted.dt.floor("3h"), "3h") if len(posts) else [],
            "new_by_day": _series(posts, posted.dt.floor("D"), "D") if len(posts) else [],
            "growth": growth, "scans": scans, "hours": hours,
            "style_days": [d.isoformat() for d in days], "styles": styles,
            "first_post": posted.min().isoformat() if len(posts) else None}
