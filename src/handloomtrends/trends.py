"""Google Trends search interest via pytrends (unofficial, free; Google may rate-limit with HTTP 429)."""
import logging
import time
from datetime import date
from pathlib import Path

import pandas as pd

from .config import TREND_ANCHOR, TREND_KEYWORDS

log = logging.getLogger("handloom")
JOURNAL = Path("journal/trends")
BATCH = 4  # Google allows 5 terms per request; one slot is the anchor


def normalise(frame: pd.DataFrame, anchor: str) -> pd.DataFrame:
    """Rescale one batch so the anchor averages 100; interest becomes comparable across batches."""
    mean = frame[anchor].mean()
    if not mean:
        return frame.drop(columns=anchor) * 0
    return frame.drop(columns=anchor) * (100 / mean)


def fetch(keywords: list[str] = TREND_KEYWORDS, anchor: str = TREND_ANCHOR, pause: float = 2.0) -> pd.DataFrame:
    """Long frame: date, keyword, value (daily interest relative to the anchor term, last ~30 days)."""
    from pytrends.request import TrendReq

    py = TrendReq(hl="en-IN", tz=-330, timeout=(5, 20))
    parts = []
    for i in range(0, len(keywords), BATCH):
        batch = keywords[i:i + BATCH]
        try:
            py.build_payload([anchor, *batch], geo="IN", timeframe="today 1-m")
            raw = py.interest_over_time()
        except Exception as exc:  # rate limits are common; keep the batches that worked
            log.warning("trends batch %s failed: %s", batch, exc)
            continue
        if not raw.empty:
            parts.append(normalise(raw[[anchor, *batch]].astype(float), anchor))
        time.sleep(pause)
    if not parts:
        return pd.DataFrame(columns=["date", "keyword", "value"])
    wide = pd.concat(parts, axis=1)
    long = wide.rename_axis("date").reset_index().melt("date", var_name="keyword", value_name="value")
    long["date"] = pd.to_datetime(long["date"]).dt.date.astype(str)
    return long.round(1)


def save(df: pd.DataFrame, day: date, root: Path = JOURNAL) -> Path:
    root.mkdir(parents=True, exist_ok=True)
    path = root / f"{day.isoformat()}.csv"
    df.to_csv(path, index=False)
    return path


def summarize(as_of: date, root: Path = JOURNAL) -> list[dict]:
    """Average interest over the last 7 days vs the 7 before, from the latest trends file up to as_of."""
    files = sorted(f for f in root.glob("*.csv") if f.stem <= as_of.isoformat())
    if not files:
        return []
    df = pd.read_csv(files[-1])
    df = df[df["keyword"].isin(TREND_KEYWORDS)]  # ignore terms from before the scope changed
    days = sorted(df["date"].unique())
    cur_days, prev_days = days[-7:], days[-14:-7]
    rows = []
    for kw, g in df.groupby("keyword"):
        cur = g[g["date"].isin(cur_days)]["value"].mean()
        prev = g[g["date"].isin(prev_days)]["value"].mean()
        change = round((cur - prev) / prev * 100) if prev and prev == prev else None
        series = [round(float(v), 1) for v in g.sort_values("date")["value"].tail(14)]
        rows.append({"keyword": kw, "series": series, "current": round(float(cur), 1),
                     "prev": None if prev != prev else round(float(prev), 1),
                     "change_pct": change})
    return sorted(rows, key=lambda r: r["current"], reverse=True)
