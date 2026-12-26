"""Builds the static dashboard: copies static/ and writes data/summary.json."""
import json
import shutil
from datetime import date, datetime, timezone
from pathlib import Path

from .. import analysis, history, journal, period

PERIOD_HOURS = 3
HISTORY_DAYS = 90  # how far back the History page reaches, by post date
STATIC = Path(__file__).parent / "static"


def build(out: Path, as_of: date | None = None) -> dict:
    summary = analysis.summarize(journal.load(14, as_of), as_of)
    summary["period"] = period.summarize(journal.load(14, as_of), journal.history(), PERIOD_HOURS)
    summary["generated_at"] = datetime.now(timezone.utc).isoformat(timespec="minutes")
    hist = history.summarize(journal.load(HISTORY_DAYS, as_of), journal.history())
    if out.exists():
        shutil.rmtree(out)
    shutil.copytree(STATIC, out)
    (out / "data").mkdir()
    (out / "data" / "summary.json").write_text(json.dumps(summary, indent=1, default=str))
    (out / "data" / "history.json").write_text(json.dumps(hist, default=str))
    return summary
