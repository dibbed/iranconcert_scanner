import asyncio
import os
import pytest
from src.config.settings import SeatConfig
from src.scanner.js_injector import JSInjector

@pytest.mark.skipif(os.getenv("TEST_BROWSER") != "1", reason="requires installed Chromium")
@pytest.mark.parametrize("markup", [
    '<div class="seatRow" id="row1"><button class="chairActive" n="8">8</button><button class="chairActive" n="9">9</button></div><div class="seatRow" id="row1"><button class="chairActive" n="8">8</button><button class="chairActive" n="9">9</button></div>',
    '<div class="seatRow" id="row1"><button class="chairActive" n="8x">8</button><button class="chairActive" n="9x">9</button></div>',
    '<div class="seatRow" id="row1"><button class="chairActive" n="8">8</button><button class="chairActive" n="9">9</button><button class="chairActive" n="9">9</button></div>',
])
def test_ambiguous_layout_has_no_clicks(markup):
    from playwright.async_api import async_playwright
    async def run():
        async with async_playwright() as pw:
            browser = await pw.chromium.launch(headless=True)
            try:
                page = await browser.new_page()
                await page.route("**/*", lambda route: route.abort())
                await page.set_content(markup)
                await page.evaluate("() => {window.clicks=0; document.addEventListener('click',()=>window.clicks++);}")
                seat = SeatConfig(row_from=1, row_to=1, group_size=2, groups_to_click=1,
                    seat_from=8, seat_to=13, scan_interval_ms=30, auto_submit=False)
                assert await JSInjector(page).inject_scanner(seat)
                await page.wait_for_timeout(200)
                assert await page.evaluate("window.clicks") == 0
            finally:
                await browser.close()
    asyncio.run(run())
