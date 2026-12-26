"""The 7-day summary as an image card: HTML rendered to a PNG by headless Chrome (as in ../ai-stock-market),
driven over the DevTools protocol on a pipe, so no extra packages are needed."""
import base64
import fcntl
import html
import json
import os
import platform
import shutil
import subprocess
import tempfile
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path

MAC_CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
WIDTH, SCALE = 600, 2
STYLE_GROUPS = (  # style card: (category, label, bar colour)
    ("product", "Product", "#a8323f"), ("fabric", "Fabric", "#c9822b"), ("colour", "Colour", "#7a1f2b"),
    ("photo colour", "Photo colour", "#b0413e"), ("body", "Body", "#2f6f6b"), ("border", "Border", "#8a5a00"), ("pallu", "Pallu", "#5b3a8c"),
    ("motif", "Motif", "#3d6b2e"))
LEAD_SHARE = 50  # % of a trend's engagement from one seller before the card names them
PLATFORM_STYLE = {"youtube": ("▶", "#e0312b"), "instagram": ("◎", "#c13584"), "facebook": ("f", "#1877f2")}
PLATFORM_ICONS = {"youtube": "▶️", "instagram": "📸", "facebook": "👍"}

CSS = """
*{box-sizing:border-box;margin:0}
body{width:600px;padding:20px;background:#f7efe0;color:#2b1a14;font:15px/1.4 -apple-system,'Segoe UI',Helvetica,sans-serif}
.head{background:linear-gradient(135deg,#5e1420,#a8323f 60%,#c9822b);color:#fff;border-radius:18px;padding:20px 22px;position:relative;overflow:hidden}
.head:after{content:"";position:absolute;right:-30px;top:-30px;width:130px;height:130px;border-radius:50%;background:#ffffff18}
.head small{font-size:11px;letter-spacing:.14em;text-transform:uppercase;opacity:.8}
.head h1{font-size:24px;margin-top:2px}.head p{opacity:.88;font-size:13px;margin-top:3px}
.kpis{display:flex;gap:8px;margin:12px 0}
.kpi{flex:1;background:#fff;border-radius:14px;padding:10px 12px;box-shadow:0 1px 3px #0001}
.kpi b{display:block;font-size:20px}.kpi span{font-size:11px;color:#7a6358;text-transform:uppercase;letter-spacing:.06em}
.sec{background:#fff;border-radius:14px;padding:13px 15px;margin-top:10px;box-shadow:0 1px 3px #0001}
.sec h2{font-size:12px;letter-spacing:.1em;text-transform:uppercase;margin-bottom:8px;display:flex;align-items:center;gap:7px}
.dot{width:9px;height:9px;border-radius:50%;display:inline-block}
.row{padding:4px 0}.line{display:flex;justify-content:space-between;align-items:center;gap:8px}
.name{font-weight:600;text-transform:capitalize}.meta{font-size:12px;color:#7a6358}
.bar{height:6px;background:#f1e7d6;border-radius:99px;margin-top:4px;overflow:hidden}.bar i{display:block;height:100%;border-radius:99px}
.chip{font-size:12px;font-weight:600;padding:2px 9px;border-radius:99px;white-space:nowrap}
.up{background:#dcf5e3;color:#14773a}.down{background:#fde2e2;color:#b42318}.new{background:#fdefc8;color:#8a5a00}
.plat{display:flex;align-items:center;gap:10px;padding:5px 0}
.badge{width:30px;height:30px;border-radius:9px;color:#fff;display:flex;align-items:center;justify-content:center;font-weight:700}
.plat div{flex:1}.plat b{text-transform:capitalize}
.spark{display:flex;align-items:flex-end;gap:2px;height:22px;width:64px}.spark i{flex:1;background:#c9822b;border-radius:2px 2px 0 0;min-height:2px}
.pair{font-size:11px;color:#7a6358;margin:8px 0 2px;text-transform:uppercase;letter-spacing:.06em}
.tags{display:flex;flex-wrap:wrap;gap:6px}.tag{background:#f7efe0;border-radius:99px;padding:3px 10px;font-size:12px}
.tag em{font-style:normal;color:#a8323f;font-weight:600}
.warn{margin-top:10px;background:#fdefc8;color:#6b4500;border-radius:14px;padding:10px 14px;font-size:13px}
.foot{text-align:center;font-size:11px;color:#9a8478;margin-top:12px}
"""


def _chip(change: int | None) -> str:
    if change is None:
        return '<span class="chip new">new</span>'
    return f'<span class="chip {"up" if change >= 0 else "down"}">{change:+d}%</span>'


def _page(body: str) -> str:
    return f"<!doctype html><meta charset=utf-8><style>{CSS}</style><body data-shown>{body}</body>"


def _head(kind: str, summary: dict) -> str:
    return (f'<div class="head"><small>{html.escape(kind)}</small><h1>Mangalagiri handloom</h1>'
            f'<p>7 days to {html.escape(summary["as_of"])} · {summary["posts"]} posts analysed</p></div>')


def _bars(rows: list[dict], colour: str, key: str = "engagement", label: str = "name") -> str:
    top = max((r[key] for r in rows), default=0) or 1
    return "".join(
        f'<div class="row"><div class="line"><span class="name">{html.escape(str(r[label]))}</span>'
        f'{_chip(r["change_pct"]) if "change_pct" in r else ""}</div>'
        f'<div class="bar"><i style="width:{max(4, round(r[key] / top * 100))}%;background:{colour}"></i></div>'
        f'<div class="meta">{r["posts"]} posts · {r[key]:,} engagement{f" · 🛒 {r['intent']}" if r.get("intent") else ""}{_lead(r)}</div></div>' for r in rows)


def _lead(row: dict) -> str:
    """Names the seller behind most of a trend's engagement, when one seller brought at least LEAD_SHARE of it."""
    if row.get("lead") and (row.get("lead_share") or 0) >= LEAD_SHARE:
        return f' · <b>{row["lead_share"]}% from {html.escape(row["lead"])}</b>'
    return ""


def _section(title: str, colour: str, inner: str) -> str:
    return (f'<div class="sec"><h2 style="color:{colour}"><span class="dot" style="background:{colour}"></span>'
            f'{html.escape(title)}</h2>{inner}</div>')


def _warn(warning: str | None) -> str:
    return f'<div class="warn">⚠️ {html.escape(warning)}</div>' if warning else ""


def overview_html(summary: dict, warning: str | None = None) -> str:
    e = html.escape
    plats = summary["platforms"]
    total = lambda k: sum(p.get(k, 0) for p in plats.values())  # noqa: E731
    kpis = "".join(f'<div class="kpi"><b>{v:,}</b><span>{k}</span></div>' for k, v in
                   (("posts", summary["posts"]), ("likes", total("likes")), ("comments", total("comments")),
                    ("views", total("views"))))
    rows = ""
    for n, p in plats.items():
        icon, colour = PLATFORM_STYLE.get(n, ("•", "#7a6358"))
        rows += (f'<div class="plat"><span class="badge" style="background:{colour}">{icon}</span>'
                 f'<div><b>{e(n)}</b><div class="meta">{p["posts"]} posts · {p["likes"]:,} likes · '
                 f'{p["comments"]:,} comments</div></div></div>')
    interest = ""
    for r in summary.get("search_interest", [])[:5]:
        top = max(r["series"], default=0) or 1
        bars = "".join(f'<i style="height:{max(8, round(v / top * 100))}%"></i>' for v in r["series"])
        interest += (f'<div class="plat"><div><b>{e(r["keyword"])}</b><div class="meta">interest {r["current"]}</div></div>'
                     f'<span class="spark">{bars}</span>{_chip(r["change_pct"])}</div>')
    body = _head("Point in time · 7-day view", summary) + f'<div class="kpis">{kpis}</div>'
    body += _section("Platforms", "#7a1f2b", rows)
    fmts = "".join(f'<div class="plat"><span class="badge" style="background:{PLATFORM_STYLE.get(f["platform"], ("", "#7a6358"))[1]}">'
                   f'{PLATFORM_STYLE.get(f["platform"], ("•",))[0]}</span><div><b>{e(f["format"])}</b><div class="meta">'
                   f'{f["posts"]} posts · {f["avg_engagement"]:,} avg engagement</div></div></div>'
                   for f in summary.get("formats", []))
    if fmts:
        body += _section("Formats · engagement per post", "#5b3a8c", fmts)
    if interest:
        body += _section("Google search interest", "#c9822b", interest)
    return _page(body + _warn(warning))


card_html = overview_html


def styles_html(summary: dict, part: int = 0) -> str | None:
    """Style cards are split in two (what the garment is, then its design parts) to stay readable in Telegram."""
    groups = STYLE_GROUPS[:4] if part == 0 else STYLE_GROUPS[4:]
    body = _head("What is trending" if part == 0 else "Design details", summary)
    shown = False
    for cat, label, colour in groups:
        rows = summary["attributes"].get(cat, [])[:4]
        if rows:
            shown = True
            body += _section(f"Top {label}", colour, _bars(rows, colour))
    if not shown:
        return None
    cov = summary.get("coverage", {})
    if cov and part == 1:
        n = summary["posts"] or 1
        body += (f'<div class="foot">Posts describing: ' + " · ".join(
            f'{c} {round(cov.get(c, 0) / n * 100)}%' for c in ("border", "pallu", "body")) + "</div>")
    return _page(body)


def combos_html(summary: dict) -> str | None:
    e = html.escape
    inner = ""
    for c in summary.get("combos", []):
        tags = "".join(f'<span class="tag">{e(r["a"])} + {e(r["b"])} <em>{r["posts"]}</em></span>'
                       for r in c["rows"][:6])
        inner += f'<div class="pair">{e(c["pair"])}</div><div class="tags">{tags}</div>'
    ph = ""
    for part, rows in summary.get("phrases", {}).items():
        if rows:
            tags = "".join(f'<span class="tag">{e(r["phrase"])} <em>{r["posts"]}</em></span>' for r in rows[:6])
            ph += f'<div class="pair">before “{e(part)}”</div><div class="tags">{tags}</div>'
    if not (inner or ph):
        return None
    body = _head("Style pairings", summary)
    if inner:
        body += _section("Popular combinations", "#a8323f", inner)
    if ph:
        body += _section("Words people use", "#2f6f6b", ph)
    return _page(body)


def buyers_html(summary: dict) -> str | None:
    """Demand signals: quoted prices, price bands by engagement, and buyers' questions from YouTube comments."""
    e = html.escape
    prices = "".join(f'<div class="plat"><div><b>{e(r["group"])}</b><div class="meta">{r["posts"]} posts · '
                     f'₹{r["min"]:,}–₹{r["max"]:,}</div></div><span class="chip new">₹{r["median"]:,} median</span></div>'
                     for r in summary.get("prices", [])[:6])
    bands = summary["attributes"].get("price", [])
    b = summary.get("buyers", {})
    asks = "".join(f'<div class="row"><div class="name" style="text-transform:none">“{e(x["comment"][:120])}”</div>'
                   f'<div class="meta">{e(x["author"])} · {e(x["title"][:60])}</div></div>'
                   for x in b.get("examples", [])[:6])
    if not (prices or bands or asks):
        return None
    body = _head("Demand signals", summary)
    if prices:
        body += _section("Quoted prices", "#8a5a00", prices)
    if bands:
        body += _section("Price bands by engagement", "#c9822b", _bars(bands[:5], "#c9822b"))
    if asks:
        body += _section(f'Buyer questions · {b["intent_comments"]} of {b["comments_read"]} comments', "#2f6f6b", asks)
    return _page(body)


def top_text(summary: dict, limit: int = 8) -> str | None:
    """Top designs as a Telegram HTML message with links (stays under the 4096 character limit)."""
    e = html.escape
    lines = [f"🏆 <b>Top designs</b> · {e(summary['as_of'])}"]
    for i, d in enumerate(summary.get("top_designs", [])[:limit], 1):
        title = e((d["title"] or d["caption"] or d["url"])[:60].strip())
        tags = e(", ".join(d["tags"][:4]))
        lines.append(f'\n{i}. {PLATFORM_ICONS.get(d["platform"], "")} <a href="{e(d["url"])}">{title}</a>\n'
                     f'   {d["engagement"]:,} eng · {d["likes"]:,} ❤ · {d["comments"]:,} 💬' + (f"\n   {tags}" if tags else ""))
    return "\n".join(lines) if len(lines) > 1 else None


IST = timezone(timedelta(hours=5, minutes=30))


def _ist(iso: str | None) -> datetime | None:
    return datetime.fromisoformat(iso).astimezone(IST) if iso else None


def window_label(period: dict) -> str:
    start, end = _ist(period["start"]), _ist(period["end"])
    if not (start and end):
        return f"last {period['hours']} hours"
    return f"{start:%d %b %H:%M} – {end:%H:%M} IST"


def period_html(period: dict) -> str:
    e = html.escape
    d = period["delta"]
    head = (f'<div class="head"><small>Period report · last {period["hours"]} hours</small><h1>{e(window_label(period))}</h1>'
            f'<p>{period["scans"]} scan(s) in this window · growth since the window started</p></div>')
    kpis = "".join(f'<div class="kpi"><b>{v}</b><span>{k}</span></div>' for k, v in (
        ("new posts", period["new_count"]), ("likes", f'+{d["likes"]:,}'), ("comments", f'+{d["comments"]:,}'),
        ("views", f'+{d["views"]:,}')))
    body = head + f'<div class="kpis">{kpis}</div>'
    if not period["scans"]:
        return _page(body + '<div class="warn">No scan ran in this window, so there is nothing to compare.</div>')
    rows = ""
    for n, p in period["platforms"].items():
        icon, colour = PLATFORM_STYLE.get(n, ("•", "#7a6358"))
        rows += (f'<div class="plat"><span class="badge" style="background:{colour}">{icon}</span><div><b>{e(n)}</b>'
                 f'<div class="meta">{p["new"]} new · +{p["likes"]:,} likes · +{p["comments"]:,} comments · '
                 f'+{p["views"]:,} views</div></div></div>')
    if rows:
        body += _section("By platform", "#7a1f2b", rows)
    if period["new_tags"]:
        tags = "".join(f'<span class="tag">{e(n)} <em>{c}</em></span>' for n, c in period["new_tags"])
        body += _section("In the new posts", "#2f6f6b", f'<div class="tags">{tags}</div>')
    risers = "".join(
        f'<div class="row"><div class="line"><span class="name">{e((r["title"] or r["caption"] or r["author"])[:48])}</span>'
        f'<span class="chip up">+{r["d_engagement"]:,}</span></div><div class="meta">{e(r["platform"])} · '
        f'+{r["d_likes"]:,} likes · +{r["d_comments"]:,} comments · +{r["d_views"]:,} views</div></div>'
        for r in period["risers"])
    if risers:
        body += _section("Fastest growing posts", "#c9822b", risers)
    if not (period["new_count"] or risers):
        body += '<div class="warn">Quiet window: no new posts and no growth on tracked posts.</div>'
    return _page(body)


def period_text(period: dict) -> str | None:
    """New posts of the window as a Telegram HTML message with links."""
    e = html.escape
    if not period["new_posts"]:
        return None
    lines = [f"🆕 <b>New in this period</b> · {e(window_label(period))}"]
    for i, d in enumerate(period["new_posts"], 1):
        title = e((d["title"] or d["caption"] or d["url"])[:60].strip())
        tags = e(", ".join(d["tags"][:4]))
        lines.append(f'\n{i}. {PLATFORM_ICONS.get(d["platform"], "")} <a href="{e(d["url"])}">{title}</a>\n'
                     f'   {d["likes"]:,} ❤ · {d["comments"]:,} 💬 · {d["views"]:,} views' + (f"\n   {tags}" if tags else ""))
    return "\n".join(lines)


def period_png(period: dict) -> tuple[bytes, str] | None:
    try:
        return render(period_html(period)), f"⏱ <b>Period report</b> · last {period['hours']}h · {html.escape(window_label(period))}"
    except Exception as err:
        print(f"period card skipped: {type(err).__name__}: {err}")
        return None


def _stack(items: list[tuple[str, dict]], unit: str = "", height: int = 84) -> str:
    """Stacked bars per platform as inline SVG: items are (label, {platform: value}), newest last."""
    if not items or not any(sum(v.values()) for _, v in items):
        return '<p class="meta">Nothing recorded in this range yet.</p>'
    w, gap = 520, 6
    bw = (w - gap * (len(items) - 1)) / len(items)
    top = max(sum(v.values()) for _, v in items) or 1
    out = f'<svg viewBox="0 0 {w} {height + 38}" width="100%">'
    for i, (label, v) in enumerate(items):
        x, y = i * (bw + gap), height
        for p in PLATFORM_STYLE:
            h = v.get(p, 0) / top * (height - 14)
            if h > 0:
                y -= h
                out += f'<rect x="{x:.1f}" y="{y:.1f}" width="{bw:.1f}" height="{h:.1f}" rx="3" fill="{PLATFORM_STYLE[p][1]}"/>'
        total = sum(v.values())
        if total:
            out += f'<text x="{x + bw / 2:.1f}" y="{y - 4:.1f}" text-anchor="middle" font-size="11" fill="#2b1a14">{total:,}{unit}</text>'
        out += (f'<text x="{x + bw / 2:.1f}" y="{height + 15}" text-anchor="middle" font-size="10" fill="#7a6358">'
                f'{html.escape(label)}</text>')
    legend = "".join(f'<tspan fill="{c}">● </tspan><tspan fill="#7a6358">{n}   </tspan>' for n, (_, c) in PLATFORM_STYLE.items())
    return out + f'<text x="0" y="{height + 32}" font-size="10">{legend}</text></svg>'


def _clock(iso: str, day: bool = False) -> str:
    t = _ist(iso)
    return f"{t:%d %b}" if day else f"{t:%H:%M}"


def history_html(hist: dict) -> str:
    """Activity over time: new posts per day and per 3-hour slot, growth between scans, best hours to post."""
    e = html.escape
    first = _ist(hist["first_post"])
    head = (f'<div class="head"><small>History · trends over time</small><h1>Day by day, slot by slot</h1>'
            f'<p>Posts since {first:%d %b} · {len({s["t"] for s in hist["scans"]})} scans recorded · IST</p></div>'
            if first else '<div class="head"><small>History</small><h1>No history yet</h1></div>')
    days = [(_clock(r["t"], True), r["posts"]) for r in hist["new_by_day"][-7:]]
    slots = [(_clock(r["t"]), r["posts"]) for r in hist["new_by_slot"][-8:]]
    growth: dict[str, dict] = {}
    for r in hist["growth"][-12:]:
        growth.setdefault(r["t"], {})[r["platform"]] = r["engagement"]
    grow = [(_clock(t), v) for t, v in list(growth.items())[-8:]]
    body = head + _section("New posts · last 7 days", "#7a1f2b", _stack(days))
    body += _section("New posts · last 24 hours, per 3-hour slot (IST)", "#a8323f", _stack(slots))
    body += _section("Growth gained between scans (engagement)", "#c9822b", _stack(grow))
    good = [h for h in hist["hours"] if h["posts"] >= 3]
    best = sorted(good, key=lambda h: h["avg_engagement"], reverse=True)[:3]
    if best:
        tags = "".join(f'<span class="tag">{h["hour"]:02d}:00 <em>{h["avg_engagement"]:,}</em> avg · {h["posts"]} posts</span>'
                       for h in best)
        body += _section("Best hours to post (IST)", "#2f6f6b", f'<div class="tags">{tags}</div>')
    return _page(body)


def _spark(values: list[int], w: int = 120, h: int = 26) -> str:
    top = max(values, default=0) or 1
    step = w / max(len(values) - 1, 1)
    pts = " ".join(f"{i * step:.1f},{h - 3 - v / top * (h - 6):.1f}" for i, v in enumerate(values))
    return (f'<svg viewBox="0 0 {w} {h}" width="{w}" height="{h}"><polyline points="{pts}" fill="none" stroke="#a8323f" '
            f'stroke-width="2" stroke-linejoin="round"/></svg>')


def styles_history_html(hist: dict) -> str | None:
    """Each category's top styles as posts-per-day sparklines, with the last 3 days against the 3 before."""
    e = html.escape
    days = hist["style_days"][-7:]
    body = (f'<div class="head"><small>History · style trends</small><h1>How styles moved</h1>'
            f'<p>Posts per day, {_clock(days[0], True)} – {_clock(days[-1], True)}</p></div>') if days else ""
    shown = False
    for cat, label, colour in STYLE_GROUPS:
        rows = ""
        for name, series in list(hist["styles"].get(cat, {}).items())[:3]:
            series = series[-7:]
            last, prev = sum(series[-3:]), sum(series[-6:-3])
            change = round((last - prev) / prev * 100) if prev else None
            rows += (f'<div class="plat"><div><b class="name">{e(name)}</b><div class="meta">{sum(series)} posts in 7 days</div></div>'
                     f'{_spark(series)}{_chip(change)}</div>')
        if rows:
            shown = True
            body += _section(label, colour, rows)
    return _page(body) if shown else None


def history_pngs(hist: dict) -> list[tuple[bytes, str]]:
    pages = [(history_html(hist), "📜 <b>History</b> · posts per day, 3-hour slots, growth between scans, best hours"),
             (styles_history_html(hist), "📈 <b>Style trends</b> · posts per day for the top styles")]
    out = []
    try:
        for page, cap in pages:
            if page:
                out.append((render(page), cap))
    except Exception as err:
        print(f"history cards skipped: {type(err).__name__}: {err}")
    return out


def caption(summary: dict) -> str:
    return f"🧵 <b>Point in time</b> · 7 days to {html.escape(summary['as_of'])} · {summary['posts']} posts"


def chrome() -> str:
    """The Chrome binary: $CHROME, the macOS app, or one on PATH."""
    for candidate in (os.environ.get("CHROME"), MAC_CHROME):
        if candidate and Path(candidate).exists():
            return candidate
    for name in ("google-chrome", "google-chrome-stable", "chromium", "chromium-browser"):
        if found := shutil.which(name):
            return found
    raise RuntimeError("Chrome not found; set CHROME to its binary")


def render(page_html: str, timeout: int = 60) -> bytes:
    """A full-height PNG of a self-contained HTML page."""
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        page = Path(tmp) / "page.html"
        page.write_text(page_html, encoding="utf-8")
        to_chrome, send = os.pipe()
        recv, from_chrome = os.pipe()

        def fds():  # in the child before exec: Chrome reads commands on fd 3 and replies on fd 4
            read, write = fcntl.fcntl(to_chrome, fcntl.F_DUPFD, 10), fcntl.fcntl(from_chrome, fcntl.F_DUPFD, 10)
            os.dup2(read, 3)
            os.dup2(write, 4)

        cmd = [chrome(), "--headless=new", "--remote-debugging-pipe", "--disable-gpu", "--hide-scrollbars",
               f"--user-data-dir={tmp}/profile", "about:blank"]
        if platform.system() == "Linux":
            cmd.insert(1, "--no-sandbox")  # CI runners run Chrome as root
        proc = subprocess.Popen(cmd, preexec_fn=fds, close_fds=False,
                                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        os.close(to_chrome)
        os.close(from_chrome)
        buf, n = b"", 0

        def call(method: str, session: str | None = None, **params) -> dict:
            nonlocal buf, n
            n += 1
            msg = {"id": n, "method": method, "params": params, **({"sessionId": session} if session else {})}
            os.write(send, json.dumps(msg).encode() + b"\0")
            while True:  # skip events and other replies until ours
                while b"\0" not in buf:
                    chunk = os.read(recv, 1 << 20)
                    if not chunk:
                        raise RuntimeError("Chrome exited")
                    buf += chunk
                raw, buf = buf.split(b"\0", 1)
                reply = json.loads(raw)
                if reply.get("id") == n:
                    if "error" in reply:
                        raise RuntimeError(f"{method}: {reply['error']}")
                    return reply.get("result", {})

        def value(session: str, expression: str):
            return call("Runtime.evaluate", session, expression=expression, returnByValue=True)["result"].get("value")

        try:
            target = call("Target.createTarget", url="about:blank")["targetId"]
            s = call("Target.attachToTarget", targetId=target, flatten=True)["sessionId"]
            call("Emulation.setDeviceMetricsOverride", s, width=WIDTH, height=200, deviceScaleFactor=SCALE, mobile=False)
            call("Page.navigate", s, url=page.as_uri())
            deadline = time.monotonic() + timeout
            while not value(s, "document.body && document.body.dataset.shown !== undefined"):
                if time.monotonic() > deadline:
                    raise TimeoutError("card never finished drawing")
                time.sleep(0.2)
            tall = int(value(s, "Math.ceil(document.documentElement.scrollHeight)"))
            call("Emulation.setDeviceMetricsOverride", s, width=WIDTH, height=tall, deviceScaleFactor=SCALE, mobile=False)
            return base64.b64decode(call("Page.captureScreenshot", s, format="png")["data"])
        finally:
            try:
                call("Browser.close")
                proc.wait(timeout=10)
            except Exception:
                proc.kill()
                proc.wait()
            os.close(send)
            os.close(recv)


def card_pngs(summary: dict, warning: str | None = None) -> list[tuple[bytes, str]]:
    """The report as (image, caption) pairs, one per category; empty when Chrome isn't available."""
    pages = [(overview_html(summary, warning), caption(summary)),
             (styles_html(summary, 0), "🎨 <b>Styles</b> · product, fabric, colour, photo colour"),
             (styles_html(summary, 1), "🪡 <b>Design details</b> · body, border, pallu, motif"),
             (combos_html(summary), "🔗 <b>Combinations</b> · what goes with what"),
             (buyers_html(summary), "🛒 <b>Demand signals</b> · prices and buyer questions")]
    out = []
    try:
        for page, cap in pages:
            if page:
                out.append((render(page), cap))
    except Exception as err:
        print(f"card images skipped: {type(err).__name__}: {err}")
        return []
    return out
