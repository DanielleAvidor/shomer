"""Builds docs/img/og.png (1200x630), the preview card shown when the site link is shared. Run: python tools/make_og.py"""
import pathlib
from playwright.sync_api import sync_playwright

ROOT = pathlib.Path(__file__).resolve().parent.parent
HTML = """<!doctype html><html lang="he" dir="rtl"><meta charset="utf-8"><style>
@font-face{font-family:"Open Sans";src:url(fonts/opensans.woff) format("woff");font-weight:400 800}
*{box-sizing:border-box}body{margin:0;width:1200px;height:630px;background:#E8EEE6;font-family:"Open Sans",sans-serif;color:#16302A;display:flex;align-items:center;padding:0 72px;gap:56px;position:relative;overflow:hidden}
.l{flex:1}.brand{display:flex;align-items:center;gap:16px;margin-bottom:34px}.brand svg{width:60px;height:60px;color:#1D4B41}.brand b{font-size:58px;font-weight:800}
h1{font-size:62px;line-height:1.18;margin:0 0 22px;font-weight:800}
p{font-size:28px;line-height:1.45;color:#41564E;margin:0 0 26px;max-width:560px}
.t{display:flex;gap:26px;font-size:23px;font-weight:600;color:#1D4B41}.t span::before{content:"✓ ";font-weight:800}
.card{width:430px;background:#FBFBF7;border-radius:28px;padding:34px;box-shadow:0 18px 50px rgba(22,48,42,.18);position:relative}
.stamp{display:inline-block;border:6px solid #9E2320;color:#9E2320;border-radius:14px;padding:6px 22px;font-size:38px;font-weight:800;transform:rotate(-4deg);margin-bottom:22px}
.k{font-size:20px;color:#41564E;margin-top:14px}.d{font-family:monospace;font-size:25px;font-weight:700;direction:ltr;text-align:right}
.bad{color:#9E2320;text-decoration:underline wavy #9E2320;text-underline-offset:6px}.ok{color:#1D4B41}
.bar{position:absolute;inset-inline:0;bottom:0;height:12px;background:#1D4B41}
</style><body>
<div class="l"><div class="brand"><svg viewBox="0 0 100 100" fill="none" aria-hidden="true"><circle cx="50" cy="50" r="45" stroke="currentColor" stroke-width="5"/><circle cx="50" cy="50" r="37" stroke="currentColor" stroke-width="2" stroke-dasharray="1.2 4.6" stroke-linecap="round"/><path d="M191 0 82 1291H243L304 554Q371 570 432.0 598.5Q493 627 533 674Q580 731 603.5 813.0Q627 895 636 988L664 1291H821L793 989Q780 855 750.0 759.5Q720 664 659 593Q603 525 521.5 485.0Q440 445 323 425Q321 425 319.0 424.5Q317 424 316 424L340 136H619Q757 136 875.0 210.5Q993 285 1070 420Q1146 557 1163 730L1216 1291H1374L1320 728Q1309 613 1276.0 512.5Q1243 412 1190 325Q1136 237 1065.0 170.0Q994 103 896 61Q832 28 759.5 14.0Q687 0 609 0Z" transform="translate(25.25 72.95) scale(.034 -.034)" fill="currentColor" stroke="currentColor" stroke-width="70" stroke-linejoin="round"/></svg><b>שומר</b></div>
<h1>בודקים הודעה<br>לפני שלוחצים</h1>
<p>משווה את הקישור לכתובת הרשמית של הארגון, ואומר בעברית פשוטה מה לעשות. אף פעם לא אומר "בטוח".</p>
<div class="t"><span>רץ אצלכם</span><span>בלי שליחה החוצה</span><span>בלי הרשמה</span></div></div>
<div class="card"><div class="stamp">אל תלחצו</div>
<div class="k">האתר שבקישור</div><div class="d bad">israelpost.paliet.top</div>
<div class="k">האתר הרשמי של דואר ישראל</div><div class="d ok">israelpost.co.il</div></div>
<div class="bar"></div></body></html>"""

def main():
    out = ROOT / "docs" / "img" / "og.png"
    tmp = ROOT / "docs" / "_og.html"
    tmp.write_text(HTML, encoding="utf-8")
    try:
        with sync_playwright() as p:
            b = p.chromium.launch(); pg = b.new_page(viewport={"width": 1200, "height": 630})
            pg.goto(tmp.as_uri()); pg.wait_for_timeout(500)
            pg.screenshot(path=str(out)); b.close()
    finally:
        tmp.unlink(missing_ok=True)
    print("wrote", out)

if __name__ == "__main__":
    main()
