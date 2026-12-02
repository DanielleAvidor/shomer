"""Smoke test for the built site: opens it in a real browser, pastes messages that are NOT among the built-in examples, and checks
that the headline the page shows is the one the Python engine gives. Usage: python tools/site_smoke.py <site-dir>"""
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

site = Path(sys.argv[1]).resolve()
handler = functools.partial(http.server.SimpleHTTPRequestHandler, directory=str(site))
handler.log_message = lambda *a, **k: None
httpd = socketserver.TCPServer(("127.0.0.1", 0), handler)
port = httpd.server_address[1]
threading.Thread(target=httpd.serve_forever, daemon=True).start()

eng = Engine()
failed = []
with sync_playwright() as p:
    b = p.chromium.launch()
    pg = b.new_page(viewport={"width": 430, "height": 900}, locale="he-IL")
    errors = []
    pg.on("pageerror", lambda e: errors.append(str(e)))
    pg.goto(f"http://127.0.0.1:{port}/")
    pg.click("#tab-check")
    for text in MESSAGES:
        want = eng.check(text).headline_he
        pg.fill("#msg", text)
        pg.click("#go")
        try:
            pg.wait_for_function("document.querySelector('#out') && document.querySelector('#out').innerText.length > 40 && !document.querySelector('#go').disabled", timeout=150000)
        except Exception as e:
            failed.append((text, "timeout", str(e)[:100])); continue
        got = pg.inner_text("#out")
        ok = want in got
        print(("OK  " if ok else "FAIL"), want, "<-", text[:50])
        if not ok: failed.append((text, want, got[:200]))
        pg.click("#again") if pg.locator("#again").count() else None
    b.close()
httpd.shutdown()
if errors: print("page errors:", errors[:3])
if failed:
    print("FAILED:", failed); sys.exit(1)
print("site smoke test passed")
