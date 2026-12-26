"""Builds the static dashboard: copies static/ and writes data/summary.json."""
import json
import shutil
from datetime import date, datetime, timezone
from pathlib import Path

from .. import analysis, journal, period

PERIOD_HOURS = 3
STATIC = Path(__file__).parent / "static"


def build(out: Path, as_of: date | None = None) -> dict:
    summary = analysis.summarize(journal.load(14, as_of), as_of)
    summary["period"] = period.summarize(journal.load(14, as_of), journal.history(), PERIOD_HOURS)
    summary["generated_at"] = datetime.now(timezone.utc).isoformat(timespec="minutes")
    if out.exists():
        shutil.rmtree(out)
    shutil.copytree(STATIC, out)
    (out / "data").mkdir()
    (out / "data" / "summary.json").write_text(json.dumps(summary, indent=1, default=str))
    return summary
