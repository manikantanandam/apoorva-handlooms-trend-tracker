"""One CSV per scan day in journal/days/. Each row is a post's metrics as seen that day.

journal/snapshots/ keeps the history: every scan appends one row per post with its counts and the scan time, never
rewritten, so growth over hours and days can be rebuilt later."""
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

import pandas as pd

from .models import FIELDS, Post

JOURNAL = Path("journal/days")
SNAPSHOTS = Path("journal/snapshots")
METRICS = ["scanned_at", "platform", "post_id", "views", "likes", "comments", "shares"]


def save(posts: list[Post], day: date, root: Path = JOURNAL) -> Path:
    """Write the day's snapshot. A rerun the same day is merged in (newest metrics win) so a scan where one
    platform failed, e.g. an API rate limit, never erases posts an earlier run collected."""
    root.mkdir(parents=True, exist_ok=True)
    path = root / f"{day.isoformat()}.csv"
    new = pd.DataFrame([p.row() for p in posts], columns=FIELDS)
    if path.exists():
        old = pd.read_csv(path, keep_default_na=False)
        new = pd.concat([old, new]).drop_duplicates(["platform", "post_id"], keep="last")
    new.to_csv(path, index=False)
    return path


def snapshot(posts: list[Post], scanned_at: datetime, root: Path = SNAPSHOTS) -> Path:
    """Append this scan's counts for every post to the day's history file (one row per post per scan)."""
    root.mkdir(parents=True, exist_ok=True)
    path = root / f"{scanned_at.date().isoformat()}.csv"
    rows = pd.DataFrame([{**{k: getattr(p, k) for k in METRICS[1:]}, "scanned_at": scanned_at.isoformat(timespec="minutes")}
                         for p in posts], columns=METRICS)
    rows.to_csv(path, mode="a", header=not path.exists(), index=False)
    return path


def history(post_ids: list[str] | None = None, root: Path = SNAPSHOTS) -> pd.DataFrame:
    """Every recorded snapshot, oldest first, optionally only for some post ids."""
    frames = [pd.read_csv(f, keep_default_na=False) for f in sorted(root.glob("*.csv"))]
    df = pd.concat(frames) if frames else pd.DataFrame(columns=METRICS)
    return df[df["post_id"].isin(post_ids)] if post_ids else df


def load(days: int, as_of: date | None = None, root: Path = JOURNAL) -> pd.DataFrame:
    """Latest snapshot of every post posted in the `days` before `as_of` (default today, UTC)."""
    as_of = as_of or datetime.now(timezone.utc).date()
    frames = [pd.read_csv(f, keep_default_na=False) for f in sorted(root.glob("*.csv"))
              if f.stem <= as_of.isoformat()]
    if not frames:
        return pd.DataFrame(columns=FIELDS)
    df = pd.concat(frames).drop_duplicates(["platform", "post_id"], keep="last")  # files are date-sorted
    df = df.reindex(columns=FIELDS, fill_value="")  # files written before photo_colour and format existed
    df[["photo_colour", "format"]] = df[["photo_colour", "format"]].fillna("")  # such rows mixed with newer ones
    posted = pd.to_datetime(df["posted_at"], utc=True, errors="coerce")
    start = pd.Timestamp(as_of - timedelta(days=days - 1), tz="UTC")
    return df[posted >= start].reset_index(drop=True)
