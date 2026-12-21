"""Optional release check. The viewer itself needs only a browser."""
import os
from pathlib import Path
from playwright.sync_api import sync_playwright

with sync_playwright() as engine:
    browser = engine.chromium.launch(executable_path=os.getenv('CHROMIUM_PATH'))
    page = browser.new_page(offline=True)
    errors = []
    page.on('pageerror', lambda e: errors.append(str(e)))
    page.on('request', lambda r: errors.append(r.url) if r.url.startswith('http') else None)
    page.set_default_timeout(4000)
    for width in (1340, 375):
        page.set_viewport_size(dict(width=width, height=900))
        page.goto((Path(__file__).resolve().parent.parent/'DISTMOB.html').as_uri())
        page.wait_for_selector('#lab')
        page.click('#loss')
        assert page.input_value('#slider') == '30'
        page.click('#change')
        assert page.input_value('#slider') == '75'
        page.click('#flat')
        page.select_option('#device','23')
        for method in ('plane','exact','sine','pinn'):
            page.click(f'[data-method="{method}"]')
        for layer in ('error','spread','rate'):
            page.select_option('#layer',layer)
        page.click('#spatial')
        for scope in ('noisy','common','trip','clean'):
            page.select_option('#scope',scope)
        page.click('#reset')
        page.click('#play')
        page.wait_for_function("document.querySelector('#slider').value>0")
        page.click('#reset')
        assert page.input_value('#slider') == '0'
        assert page.evaluate('document.documentElement.scrollWidth<=innerWidth')
        assert not errors, errors
        print(width, 'offline replay passed')
    browser.close()
