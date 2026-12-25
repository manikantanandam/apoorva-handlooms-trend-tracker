from datetime import date, datetime, timedelta, timezone

import pandas as pd

from handloomtrends import analysis, journal
from handloomtrends.models import Post

TODAY = date(2026, 12, 25)


def post(pid, days_ago, text, likes=10, comments=0, platform="youtube"):
    when = datetime(2026, 12, 25, 12, tzinfo=timezone.utc) - timedelta(days=days_ago)
    return Post(platform=platform, post_id=pid, title=text, posted_at=when.isoformat(),
                likes=likes, comments=comments)


def test_tag_finds_weave_and_colour():
    t = analysis.tag("Red Pochampally Ikkat saree")
    assert t["weave"] == ["Pochampally ikat"] and t["colour"] == ["Red"]


def test_journal_keeps_latest_snapshot_and_window(tmp_path):
    journal.save([post("a", 1, "x", likes=5)], date(2026, 12, 24), tmp_path)
    journal.save([post("a", 1, "x", likes=50), post("old", 9, "y")], date(2026, 12, 25), tmp_path)
    df = journal.load(7, TODAY, tmp_path)
    assert list(df["post_id"]) == ["a"] and df["likes"].iloc[0] == 50


def test_trends_compare_with_previous_week(tmp_path):
    journal.save([post("a", 1, "Gadwal saree", likes=200), post("b", 9, "Gadwal saree", likes=100),
                  post("c", 2, "Khadi saree", likes=40)], TODAY, tmp_path)
    s = analysis.summarize(journal.load(14, TODAY, tmp_path), TODAY)
    weave = {r["name"]: r for r in s["attributes"]["weave"]}
    assert s["posts"] == 2 and weave["Gadwal"]["change_pct"] == 100 and weave["Khadi"]["change_pct"] is None


def test_shares_outweigh_likes():
    df = pd.DataFrame([{"likes": 10, "comments": 0, "shares": 0, "views": 0},
                       {"likes": 0, "comments": 0, "shares": 3, "views": 0}])
    e = analysis.engagement(df)
    assert e[1] > e[0]


def test_trends_normalise_to_anchor_and_summarise(tmp_path):
    from handloomtrends import trends
    raw = pd.DataFrame({"anchor": [50.0, 50.0], "kw": [25.0, 50.0]})
    assert list(trends.normalise(raw, "anchor")["kw"]) == [50.0, 100.0]
    days = [f"2026-12-{d:02d}" for d in range(1, 15)]
    df = pd.DataFrame({"date": days, "keyword": "kw", "value": [10.0] * 7 + [20.0] * 7})
    trends.save(df, TODAY, tmp_path)
    (row,) = trends.summarize(TODAY, tmp_path)
    assert row["current"] == 20.0 and row["change_pct"] == 100


def test_short_words_need_word_boundaries():
    assert analysis.tag("Tired of the same old sarees?")["colour"] == []
    assert analysis.tag("#redsaree look")["colour"] == ["Red"]
    assert analysis.tag("Greenery and tribe")["colour"] == []


def test_blend_is_not_plain_silk_or_cotton():
    assert analysis.tag("Silk cotton saree")["fabric"] == ["Silk cotton"]
    assert analysis.tag("Pure cotton saree")["fabric"] == ["Pure cotton"]
    assert analysis.tag("Tussar silk saree")["fabric"] == ["Tussar"]
