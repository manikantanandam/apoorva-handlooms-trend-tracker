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
from pathlib import Path

MAC_CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
WIDTH, SCALE = 600, 2
SECTIONS = (("fabric", "Fabric"), ("colour", "Colour"), ("body", "Body"), ("border", "Border"), ("pallu", "Pallu"))
PLATFORM_ICONS = {"youtube": "▶️", "instagram": "📸", "facebook": "👍"}

CSS = """
*{box-sizing:border-box;margin:0}
body{width:600px;padding:20px;background:#fbf5ea;color:#2b1a14;font:15px/1.4 -apple-system,'Segoe UI',Helvetica,sans-serif}
.head{background:linear-gradient(135deg,#7a1f2b,#a8323f);color:#fff;border-radius:16px;padding:18px 20px}
.head h1{font-size:21px}.head p{opacity:.85;font-size:13px;margin-top:2px}
.plats{display:flex;gap:10px;margin:12px 0}
.plat{flex:1;background:#fff;border-radius:12px;padding:10px 12px;box-shadow:0 1px 3px #0001}
.plat b{display:block;font-size:13px;text-transform:capitalize}.plat span{font-size:12px;color:#7a6358}
.sec{background:#fff;border-radius:12px;padding:12px 14px;margin-top:10px;box-shadow:0 1px 3px #0001}
.sec h2{font-size:12px;letter-spacing:.08em;text-transform:uppercase;color:#a8323f;margin-bottom:6px}
.row{display:flex;justify-content:space-between;align-items:center;padding:3px 0}
.chip{font-size:12px;font-weight:600;padding:2px 9px;border-radius:99px}
.up{background:#dcf5e3;color:#14773a}.down{background:#fde2e2;color:#b42318}.new{background:#fdefc8;color:#8a5a00}
.warn{margin-top:10px;background:#fdefc8;color:#6b4500;border-radius:12px;padding:10px 14px;font-size:13px}
"""


def _chip(change: int | None) -> str:
    if change is None:
        return '<span class="chip new">new</span>'
    return f'<span class="chip {"up" if change >= 0 else "down"}">{change:+d}%</span>'


def card_html(summary: dict, warning: str | None = None) -> str:
    e = html.escape
    plats = "".join(
        f'<div class="plat"><b>{PLATFORM_ICONS.get(n, "")} {e(n)}</b><span>{p["posts"]} posts<br>'
        f'{p["likes"]:,} likes · {p["comments"]:,} comments</span></div>'
        for n, p in summary["platforms"].items())
    secs = ""
    for cat, label in SECTIONS:
        rows = "".join(f'<div class="row"><span>{e(r["name"])}</span>{_chip(r["change_pct"])}</div>'
                       for r in summary["attributes"].get(cat, [])[:3])
        if rows:
            secs += f'<div class="sec"><h2>Top {label}</h2>{rows}</div>'
    extra = f'<div class="warn">⚠️ {e(warning)}</div>' if warning else ""
    return (f"<!doctype html><meta charset=utf-8><style>{CSS}</style><body data-shown>"
            f'<div class="head"><h1>Mangalagiri trends</h1><p>7 days to {e(summary["as_of"])} · '
            f'{summary["posts"]} posts</p></div><div class="plats">{plats}</div>{secs}{extra}</body>')


def caption(summary: dict) -> str:
    return f"🧵 <b>Mangalagiri trends</b> · {html.escape(summary['as_of'])} · {summary['posts']} posts"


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


def card_png(summary: dict, warning: str | None = None) -> bytes | None:
    """The card image, or None when Chrome isn't available (the text alert still goes out)."""
    try:
        return render(card_html(summary, warning))
    except Exception as err:
        print(f"card image skipped: {type(err).__name__}: {err}")
        return None
