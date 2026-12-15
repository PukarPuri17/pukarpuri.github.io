"""Remake share.jpg (the link preview picture) from the home page's first screen. Needs Playwright.

    python -m http.server 8765        in one terminal
    python tools/share_image.py       in another
"""
import pathlib

from playwright.sync_api import sync_playwright

with sync_playwright() as p:
    browser = p.chromium.launch()
    page = browser.new_context(viewport={'width': 1200, 'height': 630}, reduced_motion='reduce').new_page()
    page.goto('http://127.0.0.1:8765/', wait_until='networkidle')
    page.evaluate("""document.querySelector('.nav').style.display = 'none';
        document.querySelector('.menu').style.display = 'none';
        document.querySelector('.switch').style.display = 'none';
        document.querySelector('.entrance .actions').style.display = 'none';""")
    page.screenshot(path=pathlib.Path(__file__).resolve().parent.parent / 'share.jpg', type='jpeg', quality=86)
    browser.close()
