"""Builds the app icons (docs/img/icon-192.png, icon-512.png, icon-maskable-512.png, apple-touch-icon.png) from brand/logo-mark.svg."""
import pathlib
from playwright.sync_api import sync_playwright

ROOT = pathlib.Path(__file__).resolve().parent.parent
svg = (ROOT / "brand" / "logo-mark.svg").read_text(encoding="utf-8")

def page(size, scale):
    inner = int(size * scale)
    return f'<html><body style="margin:0;width:{size}px;height:{size}px;background:#E8EEE6;display:flex;align-items:center;justify-content:center"><div style="width:{inner}px;height:{inner}px">{svg.replace("<svg ", "<svg width=%d height=%d " % (inner, inner), 1)}</div></body></html>'

JOBS = [("icon-192.png", 192, 0.72), ("icon-512.png", 512, 0.72), ("icon-maskable-512.png", 512, 0.56), ("apple-touch-icon.png", 180, 0.7)]
with sync_playwright() as p:
    b = p.chromium.launch()
    for name, size, scale in JOBS:
        pg = b.new_page(viewport={"width": size, "height": size})
        pg.set_content(page(size, scale))
        pg.screenshot(path=str(ROOT / "docs" / "img" / name))
        pg.close()
    b.close()
print("icons written")
