from datetime import date, datetime, timedelta, timezone

import pandas as pd

from handloomtrends import analysis, journal
from handloomtrends.models import Post

TODAY = date(2026, 12, 25)


def post(pid, days_ago, text, likes=10, comments=0, platform="youtube"):
    when = datetime(2026, 12, 25, 12, tzinfo=timezone.utc) - timedelta(days=days_ago)
    return Post(platform=platform, post_id=pid, title=text, posted_at=when.isoformat(),
                likes=likes, comments=comments)


def test_tag_finds_product_fabric_colour_motif():
    t = analysis.tag("Red Mangalagiri cotton saree with Nizam border")
    assert t["product"] == ["Saree"] and t["fabric"] == ["Mangalagiri cotton"]
    assert t["colour"] == ["Red"] and t["border"] == ["Nizam border"]


def test_journal_keeps_latest_snapshot_and_window(tmp_path):
    journal.save([post("a", 1, "x", likes=5)], date(2026, 12, 24), tmp_path)
    journal.save([post("a", 1, "x", likes=50), post("old", 9, "y")], date(2026, 12, 25), tmp_path)
    df = journal.load(7, TODAY, tmp_path)
    assert list(df["post_id"]) == ["a"] and df["likes"].iloc[0] == 50


def test_trends_compare_with_previous_week(tmp_path):
    journal.save([post("a", 1, "Mangalagiri handloom cotton saree", likes=200), post("b", 9, "Mangalagiri handloom cotton saree", likes=100),
                  post("c", 2, "Mangalagiri handloom pattu dress material", likes=40),
                  post("x", 2, "Kanchipuram silk saree", likes=999)], TODAY, tmp_path)
    s = analysis.summarize(journal.load(14, TODAY, tmp_path), TODAY)
    fabric = {r["name"]: r for r in s["attributes"]["fabric"]}
    assert s["posts"] == 2  # the Kanchipuram post is out of scope
    assert fabric["Mangalagiri cotton"]["change_pct"] == 100 and fabric["Mangalagiri pattu"]["change_pct"] is None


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
    df = pd.DataFrame({"date": days, "keyword": "mangalagiri saree", "value": [10.0] * 7 + [20.0] * 7})
    trends.save(df, TODAY, tmp_path)
    (row,) = trends.summarize(TODAY, tmp_path)
    assert row["current"] == 20.0 and row["change_pct"] == 100


def test_short_words_need_word_boundaries():
    assert analysis.tag("Tired of the same old sarees?")["colour"] == []
    assert analysis.tag("#redsaree look")["colour"] == ["Red"]
    assert analysis.tag("Greenery and tribe")["colour"] == []


def test_only_mangalagiri_handloom_posts_are_relevant():
    assert analysis.is_relevant("New Managalagiri handloom pattu saree")
    assert analysis.is_relevant("Mangalagiri hand-woven cotton dress material")
    assert not analysis.is_relevant("Handloom Kanchipuram silk")  # not Mangalagiri
    assert not analysis.is_relevant("Mangalagiri cotton saree")  # not stated as handloom
    assert not analysis.is_relevant("Mangalagiri powerloom handloom look saree")  # power loom


def test_dress_material_and_pattu_tags():
    t = analysis.tag("Mangalagiri pattu dress material")
    assert t["product"] == ["Dress material"] and t["fabric"] == ["Mangalagiri pattu"]


def test_instagram_business_discovery_parsing_and_window():
    import httpx
    from handloomtrends.collectors import instagram

    body = {"business_discovery": {"username": "brand", "media": {"data": [
        {"id": "1", "caption": "Red Mangalagiri handloom cotton saree", "timestamp": "2026-12-24T10:00:00+0000",
         "permalink": "https://instagram.com/p/1", "like_count": 40, "comments_count": 3, "media_url": "m"},
        {"id": "2", "timestamp": "2026-11-01T10:00:00+0000", "like_count": 9, "comments_count": 0},
    ]}}}
    client = httpx.Client(transport=httpx.MockTransport(lambda req: httpx.Response(200, json=body)))
    posts = instagram.fetch(client, "uid", "tok", "brand", datetime(2026, 12, 18, tzinfo=timezone.utc))
    assert [(p.post_id, p.likes, p.comments, p.author, p.query) for p in posts] == [("1", 40, 3, "brand", "@brand")]
    assert analysis.tag(posts[0].caption)["fabric"] == ["Mangalagiri cotton"]


def test_instagram_hashtag_search_collects_and_filters_by_window():
    import httpx
    from handloomtrends.collectors import instagram

    def handler(req: httpx.Request) -> httpx.Response:
        if req.url.path.endswith("ig_hashtag_search"):
            return httpx.Response(200, json={"data": [{"id": "H1"}]})
        return httpx.Response(200, json={"data": [
            {"id": "m1", "caption": "Mangalagiri handloom pattu saree", "timestamp": "2026-12-25T09:00:00+0000",
             "permalink": "https://instagram.com/p/m1", "like_count": 20, "comments_count": 1},
            {"id": "old", "timestamp": "2026-10-01T09:00:00+0000", "like_count": 5, "comments_count": 0}]})

    client = httpx.Client(transport=httpx.MockTransport(handler))
    posts = instagram.fetch_hashtag(client, "uid", "tok", "mangalagirisarees", datetime(2026, 12, 18, tzinfo=timezone.utc))
    assert {p.post_id for p in posts} == {"m1"} and posts[0].query == "#mangalagirisarees" and posts[0].likes == 20


def test_rerun_same_day_merges_instead_of_overwriting(tmp_path):
    journal.save([post("yt1", 1, "Mangalagiri handloom", likes=5),
                  post("ig1", 1, "Mangalagiri handloom", platform="instagram")], TODAY, tmp_path)
    journal.save([post("yt1", 1, "Mangalagiri handloom", likes=9)], TODAY, tmp_path)  # Instagram failed this time
    df = journal.load(7, TODAY, tmp_path)
    assert sorted(df["post_id"]) == ["ig1", "yt1"] and df[df["post_id"] == "yt1"]["likes"].iloc[0] == 9


def test_instagram_stops_on_rate_limit():
    import httpx
    from handloomtrends.collectors import instagram

    calls = []

    def handler(req: httpx.Request) -> httpx.Response:
        calls.append(req.url.path)
        return httpx.Response(403, json={"error": {"message": "(#4) Application request limit reached", "code": 4}})

    real = httpx.Client
    instagram.httpx.Client = lambda **kw: real(transport=httpx.MockTransport(handler))
    try:
        assert instagram.collect(datetime(2026, 12, 18, tzinfo=timezone.utc), {"IG_USER_ID": "u", "IG_ACCESS_TOKEN": "t"}) == []
    finally:
        instagram.httpx.Client = real
    assert len(calls) == 1  # gave up after the first rejected call


def _debug_token_client(data):
    import httpx
    return httpx.Client(transport=httpx.MockTransport(lambda req: httpx.Response(200, json={"data": data})))


def test_instagram_token_warning():
    from handloomtrends import alert
    now = 1_000_000_000
    env = {"IG_ACCESS_TOKEN": "t"}
    day = 86400
    soon = _debug_token_client({"is_valid": True, "expires_at": now + 10 * day, "data_access_expires_at": now + 80 * day})
    assert "expires in 10 days" in alert.instagram_token_warning(env, soon, now)
    later_data = _debug_token_client({"is_valid": True, "expires_at": now + 60 * day, "data_access_expires_at": now + 5 * day})
    assert "expires in 5 days" in alert.instagram_token_warning(env, later_data, now)  # the earlier of the two
    assert alert.instagram_token_warning(env, _debug_token_client({"is_valid": True, "expires_at": now + 60 * day}), now) is None
    assert "INVALID" in alert.instagram_token_warning(env, _debug_token_client({"is_valid": False}), now)
    assert alert.instagram_token_warning({}, None, now) is None


def test_instagram_token_warning_when_token_is_fully_expired():
    import httpx
    from handloomtrends import alert
    expired = httpx.Client(transport=httpx.MockTransport(lambda req: httpx.Response(
        400, json={"error": {"message": "Error validating access token", "code": 190}})))
    other = httpx.Client(transport=httpx.MockTransport(lambda req: httpx.Response(
        500, json={"error": {"message": "temporary", "code": 2}})))
    assert "INVALID" in alert.instagram_token_warning({"IG_ACCESS_TOKEN": "t"}, expired)
    assert alert.instagram_token_warning({"IG_ACCESS_TOKEN": "t"}, other) is None  # an outage is not an alarm


def test_summary_has_search_series_expected_platforms_and_timestamp(tmp_path):
    from handloomtrends import trends
    from handloomtrends.site import build
    days = [f"2026-12-{d:02d}" for d in range(1, 15)]
    trends.save(pd.DataFrame({"date": days, "keyword": "mangalagiri saree", "value": range(14)}), TODAY, tmp_path / "t")
    journal.save([post("a", 1, "Mangalagiri handloom saree")], TODAY, tmp_path / "j")
    s = analysis.summarize(journal.load(14, TODAY, tmp_path / "j"), TODAY, root=tmp_path / "t")
    assert s["expected_platforms"] == ["youtube", "instagram"] and set(s["platforms"]) == {"youtube"}
    assert s["search_interest"][0]["series"] == [float(v) for v in range(14)]


def test_part_colours_border_body_pallu_and_phrases():
    text = "Maroon border with yellow colour pallu, plain body, gap border, zari pallu and tassels"
    t = analysis.tag(text)
    assert t["border colour"] == ["Red"] and t["pallu colour"] == ["Yellow"] and t["body colour"] == []
    assert t["border"] == ["Gap border"] and t["body"] == ["Plain body"]
    assert set(t["pallu"]) == {"Zari / rich pallu", "Tassels"}


def test_combos_and_phrases_and_coverage(tmp_path):
    journal.save([post("a", 1, "Mangalagiri handloom cotton saree nizam border zari pallu", likes=100),
                  post("b", 2, "Mangalagiri handloom pattu saree nizam border zari pallu", likes=50),
                  post("c", 9, "Mangalagiri handloom cotton saree nizam border zari pallu", likes=40),
                  post("d", 2, "Mangalagiri handloom cotton saree", likes=5)], TODAY, tmp_path)
    s = analysis.summarize(journal.load(14, TODAY, tmp_path), TODAY, root=tmp_path / "none")
    row = next(c for c in s["combos"] if c["pair"] == "border × pallu")["rows"][0]
    assert (row["a"], row["b"], row["posts"], row["engagement"], row["change_pct"]) == ("Nizam border", "Zari / rich pallu", 2, 150, 275)
    assert s["phrases"]["border"][0]["phrase"] == "nizam border" and s["phrases"]["border"][0]["posts"] == 2
    assert s["coverage"]["border"] == 2 and s["posts"] == 3


def test_catalogue_posts_do_not_create_combinations(tmp_path):
    journal.save([post("a", 1, "Mangalagiri handloom saree: nizam border, gap border, temple border, thread border, zari pallu")],
                 TODAY, tmp_path)
    s = analysis.summarize(journal.load(14, TODAY, tmp_path), TODAY, root=tmp_path / "none")
    assert not any(c["pair"] == "border × pallu" for c in s["combos"])


def test_cards_split_the_report_by_category():
    from handloomtrends import card
    summary = {"as_of": "2026-12-26", "posts": 3, "platforms": {"youtube": {"posts": 3, "likes": 10, "comments": 2}},
               "attributes": {"colour": [{"name": "Red", "posts": 2, "engagement": 9, "change_pct": None},
                                         {"name": "Gold", "posts": 1, "engagement": 4, "change_pct": -5}]},
               "combos": [], "phrases": {}, "top_designs": []}
    assert "token expires" in card.overview_html(summary, "token expires") and "youtube" in card.overview_html(summary)
    page = card.styles_html(summary)
    assert "Red" in page and "-5%" in page and "new" in page
    assert "Top Border" not in page  # categories without rows are left out
    assert card.combos_html(summary) is None and card.top_text(summary) is None


def test_youtube_refresh_updates_counts(monkeypatch):
    from handloomtrends.collectors import youtube
    from handloomtrends.models import Post
    monkeypatch.setattr(youtube, "_get", lambda c, path, **kw: {"items": [
        {"id": "a", "statistics": {"viewCount": "900", "likeCount": "40", "commentCount": "3"}}]})
    out = youtube.refresh_stats([Post(platform="youtube", post_id="a", views=1, likes=1)], {"YOUTUBE_API_KEY": "k"})
    assert (out[0].views, out[0].likes, out[0].comments) == (900, 40, 3)
    assert youtube.refresh_stats([Post(platform="youtube", post_id="a")], {}) == []  # no key, nothing refreshed


def test_snapshots_append_every_scan(tmp_path):
    from datetime import datetime, timezone
    from handloomtrends import journal
    from handloomtrends.models import Post
    t1, t2 = datetime(2026, 12, 26, 3, 0, tzinfo=timezone.utc), datetime(2026, 12, 26, 6, 0, tzinfo=timezone.utc)
    journal.snapshot([Post(platform="youtube", post_id="a", views=10)], t1, tmp_path)
    journal.snapshot([Post(platform="youtube", post_id="a", views=25)], t2, tmp_path)
    h = journal.history(root=tmp_path)
    assert list(h["views"]) == [10, 25] and h["scanned_at"].nunique() == 2
    assert journal.history(["zzz"], tmp_path).empty


def test_instagram_refresh_updates_top_posts_and_skips_failures(monkeypatch):
    import httpx
    from handloomtrends.collectors import instagram
    from handloomtrends.models import Post

    def get(self, url, params=None, **kw):
        if url.endswith("/bad"):
            return httpx.Response(400, json={"error": {"code": 10}}, request=httpx.Request("GET", url))
        return httpx.Response(200, json={"like_count": 50, "comments_count": 7}, request=httpx.Request("GET", url))

    monkeypatch.setattr(httpx.Client, "get", get)
    posts = [Post(platform="instagram", post_id="ok", likes=5, query="#saree"),
             Post(platform="instagram", post_id="bad", likes=4, query="#saree"),
             Post(platform="instagram", post_id="low", likes=1, query="#saree")]
    out = instagram.refresh_stats(posts, {"IG_USER_ID": "u", "IG_ACCESS_TOKEN": "t"}, top=2)
    assert [(p.post_id, p.likes, p.comments) for p in out] == [("ok", 50, 7)]  # "bad" refused, "low" not in the top 2
    assert instagram.refresh_stats(posts, {}) == []


def test_period_report_shows_new_posts_and_growth():
    from datetime import datetime, timezone
    from handloomtrends import period
    now = datetime(2026, 12, 26, 12, 0, tzinfo=timezone.utc)
    posts = pd.DataFrame([
        post("old", 1, "Mangalagiri handloom pattu saree gap border").row(),
        {**post("fresh", 1, "Mangalagiri handloom cotton saree").row(), "posted_at": "2026-12-26T10:30:00+00:00"}])
    hist = pd.DataFrame([
        ("2026-12-26T08:00+00:00", "youtube", "old", 0, 10, 1, 0), ("2026-12-26T11:00+00:00", "youtube", "old", 0, 25, 2, 0),
        ("2026-12-26T11:00+00:00", "youtube", "fresh", 0, 4, 0, 0), ("2026-12-26T12:00+00:00", "youtube", "fresh", 0, 9, 1, 0),
        ("2026-12-26T12:00+00:00", "youtube", "old", 0, 30, 2, 0)],
        columns=["scanned_at", "platform", "post_id", "views", "likes", "comments", "shares"])
    r = period.summarize(posts, hist, 3, now)
    assert r["new_count"] == 1 and r["scans"] == 2
    assert r["delta"]["likes"] == 9 + 20 and r["risers"][0]["d_likes"] == 20  # fresh: all 9, old: 30 - 10
    from handloomtrends import card
    assert "Fastest growing" in card.period_html(r) and period.summarize(posts, hist.iloc[:0], 3, now)["scans"] == 0


def test_history_buckets_new_posts_and_growth_between_scans():
    from handloomtrends import history
    posts = pd.DataFrame([post("a", 1, "Mangalagiri handloom pattu saree gold border").row(),
                          post("b", 1, "Mangalagiri handloom cotton saree").row()])
    hist = pd.DataFrame([("2026-12-26T06:00+00:00", "youtube", "a", 0, 10, 0, 0), ("2026-12-26T09:00+00:00", "youtube", "a", 0, 25, 1, 0),
                         ("2026-12-26T09:00+00:00", "youtube", "b", 0, 3, 0, 0)],
                        columns=["scanned_at", "platform", "post_id", "views", "likes", "comments", "shares"])
    h = history.summarize(posts, hist)
    assert sum(sum(s["posts"].values()) for s in h["new_by_day"]) == 2 and len(h["hours"]) == 24
    assert h["growth"][0]["likes"] == 15 and h["growth"][0]["posts"] == 1  # only post "a" is in both scans
    assert history.summarize(posts.iloc[:0], hist.iloc[:0])["new_by_slot"] == []


def test_history_cards_render_from_the_series():
    from handloomtrends import card
    hist = {"first_post": "2026-12-19T08:00:00+05:30", "scans": [{"t": "2026-12-26T15:43:00+05:30"}],
            "new_by_day": [{"t": "2026-12-25T00:00:00+05:30", "posts": {"youtube": 4, "instagram": 2}},
                           {"t": "2026-12-26T00:00:00+05:30", "posts": {"youtube": 1}}],
            "new_by_slot": [], "growth": [{"t": "2026-12-26T15:43:00+05:30", "platform": "youtube", "engagement": 900}],
            "hours": [{"hour": 10, "posts": 5, "avg_engagement": 700}] + [{"hour": h, "posts": 0, "avg_engagement": 0} for h in range(1, 24)],
            "style_days": ["2026-12-24", "2026-12-25", "2026-12-26"], "styles": {"colour": {"Gold": [1, 3, 5]}}}
    page = card.history_html(hist)
    assert "Nothing recorded" in page and "10:00" in page and "900" in page
    assert "Gold" in card.styles_history_html(hist) and card.styles_history_html({**hist, "styles": {}}) is None
def test_telegram_post_retries_network_errors(monkeypatch):
    import httpx
    from handloomtrends import alert
    monkeypatch.setenv("TELEGRAM_BOT_TOKEN", "t")
    monkeypatch.setattr(alert.time, "sleep", lambda s: None)
    calls = []

    def post(url, **kw):
        calls.append(url)
        if len(calls) < 3:
            raise httpx.ConnectError("reset")
        return httpx.Response(200, request=httpx.Request("POST", url))
    monkeypatch.setattr(alert.httpx, "post", post)
    alert._post("sendMessage", data={})
    assert len(calls) == 3


def test_tag_reads_telugu():
    t = analysis.tag("మంగళగిరి చేనేత ఎర్రని బోర్డర్‌తో పట్టు చీరలు")
    assert t["product"] == ["Saree"] and t["fabric"] == ["Mangalagiri pattu"]
    assert t["border colour"] == ["Red"]
    assert analysis.is_relevant("మంగళగిరి హ్యాండ్‌లూమ్స్ చీరలు")  # zero-width joiner inside the word


def test_trends_skip_catalogue_posts_and_name_the_lead_seller():
    rows = [post("a", 1, "Mangalagiri handloom red saree", likes=300), post("b", 1, "Mangalagiri handloom red saree", likes=100),
            post("live", 1, "Mangalagiri handloom live sale red green blue pink saree", likes=5000)]
    rows[0].author, rows[1].author, rows[2].author = "big", "small", "big"
    df = analysis.prepare(pd.DataFrame([p.row() for p in rows]))
    red = {r["name"]: r for r in analysis.trends(df, df.iloc[:0])["colour"]}["Red"]
    assert red["posts"] == 2 and red["engagement"] == 400  # the live video names 4 colours: counts for none
    assert red["lead"] == "big" and red["lead_share"] == 75


def test_photo_colour_names_the_saree_not_skin_or_background():
    from PIL import Image
    from handloomtrends import photo
    img = Image.new("RGB", (100, 100), (250, 250, 250))  # white background
    img.paste((150, 20, 40), (30, 25, 70, 80))  # maroon saree in the centre
    img.paste((224, 172, 140), (40, 20, 60, 35))  # face
    assert photo.dominant(img) == "Red"
    assert photo.dominant(Image.new("RGB", (50, 50), (245, 245, 240))) == "White"


def test_load_reads_journal_files_without_photo_colour(tmp_path):
    pd.DataFrame([post("a", 1, "x").row()]).drop(columns="photo_colour").to_csv(tmp_path / "2026-12-24.csv", index=False)
    df = journal.load(7, TODAY, tmp_path)
    assert df["photo_colour"].tolist() == [""] and "photo colour" in analysis.prepare(df)["tags"][0]


def test_youtube_format_from_length_and_live():
    from handloomtrends.collectors import youtube
    assert youtube._format({"contentDetails": {"duration": "PT59S"}}) == "Short"
    assert youtube._format({"contentDetails": {"duration": "PT2M30S"}}) == "Short"
    assert youtube._format({"contentDetails": {"duration": "PT1H2M"}}) == "Video"
    assert youtube._format({"contentDetails": {"duration": "PT3H"}, "liveStreamingDetails": {}}) == "Live"


def test_formats_rank_engagement_per_post():
    rows = [post("a", 1, "x", likes=10), post("b", 1, "x", likes=30), post("c", 1, "x", likes=500), post("d", 1, "x")]
    rows[0].format, rows[1].format, rows[2].format = "Short", "Short", "Live"  # d predates formats
    out = analysis.formats(analysis.prepare(pd.DataFrame([p.row() for p in rows])))
    assert [(r["format"], r["posts"], r["avg_engagement"]) for r in out] == [("Live", 1, 500), ("Short", 2, 20)]


def test_price_takes_lowest_quoted_amount():
    assert analysis.price("Upto ₹2,000/- Only ₹1,000/-") == 1000  # offer price over MRP
    assert analysis.price("Mangalagiri pattu Price : 2900/- free shipping") == 2900
    assert analysis.price("Rs.1450 call 9876543210 since 1957") == 1450  # phone and year are not prices
    assert analysis.price("blouse ₹150") is None and analysis.price("no price here") is None
    assert analysis.price_band(999) == "Under ₹1,000" and analysis.price_band(7000) == "₹6,000+"


def test_intent_comments_find_buyers_not_sellers():
    got = analysis.intent_comments("Cost sir || Super collection || I want that material || "
                                   "కాస్ట్ కూడా చెప్పవచ్చు గా || Whatsapp 9876543210 for orders")
    assert got == ["Cost sir", "I want that material", "కాస్ట్ కూడా చెప్పవచ్చు గా"]


def test_summary_has_prices_and_buyers(tmp_path):
    a = post("a", 1, "Mangalagiri handloom pattu saree ₹2,500", likes=100)
    a.top_comments = "price entha? || nice"
    journal.save([a, post("b", 1, "Mangalagiri handloom cotton saree Rs 900")], TODAY, tmp_path)
    s = analysis.summarize(journal.load(14, TODAY, tmp_path), TODAY)
    assert {r["group"]: r["median"] for r in s["prices"]} == {"Mangalagiri pattu saree": 2500, "Mangalagiri cotton saree": 900}
    assert s["buyers"]["intent_comments"] == 1 and s["buyers"]["examples"][0]["comment"] == "price entha?"
    assert {r["name"]: r["intent"] for r in s["attributes"]["fabric"]} == {"Mangalagiri pattu": 1, "Mangalagiri cotton": 0}
