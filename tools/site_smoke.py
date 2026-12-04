"""Smoke test for the built site: opens it in a real browser, pastes messages that are NOT among the built-in examples, and checks
that the headline the page shows is the one the Python engine gives.
Usage: python tools/site_smoke.py <site-dir>   or   python tools/site_smoke.py https://<live-address>/"""
import http.server, socketserver, sys, threading, functools
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from shomer.engine import Engine

MESSAGES = [
    "בנק מזרחי: חשבונך ייחסם היום. היכנסו https://mizrahi-secure.top/login",
    "היי אמא, החלפתי מספר. אפשר להעביר לי 1,800 שקל דחוף? אל תגידי לאבא",
    "דואר ישראל: החבילה שלך הגיעה לסניף. מעקב: https://israelpost.co.il/track/12345",
    "נתראה מחר בארוחת ערב אצל סבתא",
    "בנק הפועלים: פעילות חשודה. התקשרו עכשיו 03-5551234",
]

arg = sys.argv[1]
httpd = None
if arg.startswith("http"):
    url = arg if arg.endswith("/") else arg + "/"
else:
    site = Path(arg).resolve()
    handler = functools.partial(http.server.SimpleHTTPRequestHandler, directory=str(site))
    handler.log_message = lambda *a, **k: None
    httpd = socketserver.TCPServer(("127.0.0.1", 0), handler)
    url = f"http://127.0.0.1:{httpd.server_address[1]}/"
    threading.Thread(target=httpd.serve_forever, daemon=True).start()

eng = Engine()
failed = []
with sync_playwright() as p:
    b = p.chromium.launch()
    pg = b.new_page(viewport={"width": 430, "height": 900}, locale="he-IL")
    errors = []
    pg.on("pageerror", lambda e: errors.append(str(e)))
    pg.on("console", lambda m: errors.append(m.text) if m.type == "error" else None)
    from urllib.parse import urlparse
    site_host = urlparse(url).netloc
    seen = []
    pg.on("request", lambda r: seen.append((r.method, r.url)))
    pg.goto(url)
    pg.click("#tab-check")
    for text in MESSAGES:
        want = eng.check(text).headline_he
        pg.fill("#msg", text)
        pg.click("#go")
        try:
            pg.locator("#out").filter(has_text=want).wait_for(timeout=150000)
        except Exception:
            pass
        pg.locator("#go").wait_for(state="visible", timeout=30000)
        for _ in range(60):
            if pg.locator("#go").is_enabled(): break
            pg.wait_for_timeout(500)
        got = pg.inner_text("#out")
        ok = want in got
        print(("OK  " if ok else "FAIL"), want, "<-", text[:50])
        if not ok: failed.append((text, want, got[:200]))
        pg.click("#again") if pg.locator("#again").count() else None
    # Privacy and security claims the page makes, checked on the real page:
    foreign = [u for m, u in seen if not u.startswith(("data:", "blob:")) and urlparse(u).netloc != site_host]
    writes = [(m, u) for m, u in seen if m not in ("GET", "HEAD")]
    og = pg.locator('meta[property="og:image"]').get_attribute("content") or ""
    if not og.endswith("/og.png"): failed.append(("og:image missing", og, ""))
    elif url.startswith("http://127"):
        import urllib.request
        try:
            if urllib.request.urlopen(url + "og.png", timeout=10).status != 200: failed.append(("og.png not served", "", ""))
        except Exception as e: failed.append(("og.png not served", str(e)[:80], ""))
    # The page can be installed and used offline, and a message shared into it is checked and then removed from the address.
    import json, urllib.request
    if url.startswith("http://127"):
        man = json.loads(urllib.request.urlopen(url + "manifest.webmanifest", timeout=10).read())
        if not (man.get("share_target") and man.get("display") == "standalone" and len(man.get("icons", [])) >= 2): failed.append(("manifest incomplete", str(man)[:120], ""))
        for ic in man["icons"]:
            if urllib.request.urlopen(url + ic["src"], timeout=10).status != 200: failed.append(("icon not served", ic["src"], ""))
        pg.evaluate("navigator.serviceWorker.ready.then(() => 1)")
        shared = "דואר ישראל: החבילה שלך ממתינה. https://israelpost-il.shop/pay"
        from urllib.parse import quote
        want = eng.check(shared).headline_he
        pg.goto(url + "?text=" + quote(shared)); pg.locator("#out").filter(has_text=want).wait_for(timeout=150000)
        if "text=" in pg.url: failed.append(("shared text left in the address", pg.url[:80], ""))
        pg.context.set_offline(True)
        pg.goto(url + "?text=" + quote(shared))
        try:
            pg.locator("#out").filter(has_text=want).wait_for(timeout=150000)
        except Exception:
            failed.append(("offline check failed", want, pg.inner_text("body")[:120]))
        pg.context.set_offline(False)
    csp = pg.locator('meta[http-equiv="Content-Security-Policy"]').get_attribute("content") or ""
    stored = str(pg.context.storage_state())
    for text in MESSAGES:
        if text[:25] in stored: failed.append((text, "message text found in browser storage", ""))
    if foreign: failed.append(("requests to other hosts", foreign[:5], ""))
    if writes: failed.append(("non-GET requests", writes[:5], ""))
    if "default-src 'none'" not in csp or "'unsafe-eval'" in csp or "connect-src 'self'" not in csp:
        failed.append(("content security policy too loose", csp, ""))
    print("requests:", len(seen), "| other hosts:", len(foreign), "| non-GET:", len(writes), "| CSP ok:", not any("security policy" in str(f[0]) for f in failed))
    b.close()
if httpd: httpd.shutdown()
if errors: print("page errors:", errors[:3])
if failed:
    print("FAILED:", failed); sys.exit(1)
print("site smoke test passed")
