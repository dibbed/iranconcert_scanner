import asyncio
import json
import os
from unittest.mock import AsyncMock, MagicMock

import pytest

from src.browser.manager import BrowserManager
from src.config.manager import ConfigManager
from src.config.settings import ConfigModel, SeatConfig, is_allowed_url
from src.scanner.js_injector import JSInjector
from src.utils.exceptions import BrowserError, ConfigurationError
from src.utils.helpers import is_valid_datetime_format, parse_coordinates, get_polygon_centroid


def config():
    return ConfigModel(url="https://www.iranconcert.com/", datetime="2026-12-07 20:00")


@pytest.mark.parametrize("url", ["http://iranconcert.com", "https://iranconcert.com.evil.test",
    "https://iranconcert.com@evil.test/", "https://iranconcert.com:444", "https://evil.test"])
def test_disallowed_url(url):
    assert not is_allowed_url(url)


def test_config_defaults():
    assert not config().validate()
    assert not config().seat_config.auto_submit
    assert not config().debug


@pytest.mark.parametrize("date", ["2026-02-30 20:00", "2026-13-01 20:00", "2026-01-01 25:00", "2026-1-01 20:00"])
def test_invalid_date(date):
    assert not is_valid_datetime_format(date)


def test_geometry():
    assert parse_coordinates("1,2,3") == []
    assert parse_coordinates("1,,2,3") == []
    assert parse_coordinates("nan,2,3,4") == []
    points = [(1, 1), (5, 1), (5, 3), (1, 3)]
    assert get_polygon_centroid(points) == pytest.approx((3, 2))
    assert get_polygon_centroid(points[::-1]) == pytest.approx((3, 2))


def test_invalid_config_not_cached(tmp_path):
    p = tmp_path / "config.json"
    p.write_text(json.dumps({"url": "https://evil.test"}))
    manager = ConfigManager(str(p))
    with pytest.raises(ConfigurationError):
        manager.load_config()
    p.write_text(json.dumps({"url": "https://iranconcert.com", "datetime": "2026-12-07 20:00",
        "seat_config": {"GROUP_SIZE": 2}}))
    loaded = manager.load_config()
    assert loaded.seat_config.group_size == 2
    assert not loaded.seat_config.auto_submit


def test_explicit_missing_config(tmp_path):
    with pytest.raises(ConfigurationError):
        ConfigManager(str(tmp_path / "missing.json")).load_config()


def test_invalid_env(tmp_path, monkeypatch):
    p = tmp_path / "config.json"
    p.write_text("{}")
    monkeypatch.setenv("IRANCONCERT_DEBUG", "maybe")
    with pytest.raises(ConfigurationError):
        ConfigManager(str(p)).load_config()


def test_close_continues_after_failure():
    m = BrowserManager(config())
    page = m.page = MagicMock(close=AsyncMock(side_effect=RuntimeError("close failed")))
    ctx = m.context = MagicMock(close=AsyncMock())
    browser = m.browser = MagicMock(close=AsyncMock())
    pw = m.playwright = MagicMock(stop=AsyncMock())
    with pytest.raises(BrowserError):
        asyncio.run(m.close())
    page.close.assert_awaited_once()
    ctx.close.assert_awaited_once()
    browser.close.assert_awaited_once()
    pw.stop.assert_awaited_once()
    assert m.page is m.context is m.browser is m.playwright is None
    asyncio.run(m.close())


def test_http_error_is_not_success():
    m = BrowserManager(config())
    m.page = MagicMock(url=m.config.url, goto=AsyncMock(return_value=MagicMock(status=429)))
    with pytest.raises(BrowserError):
        asyncio.run(m.navigate_to_url())


def test_redirect_outside_service_rejected():
    m = BrowserManager(config())
    m.page = MagicMock(url="https://example.com/", goto=AsyncMock(return_value=MagicMock(status=200)))
    with pytest.raises(BrowserError):
        asyncio.run(m.navigate_to_url())


@pytest.mark.skipif(os.getenv("TEST_BROWSER") != "1", reason="requires installed Chromium")
@pytest.mark.parametrize("auto_submit, cancel, expected", [(False, False, 0), (True, True, 0), (True, False, 1)])
def test_local_browser_no_duplicate_actions(auto_submit, cancel, expected):
    from playwright.async_api import async_playwright

    async def run():
        async with async_playwright() as pw:
            browser = await pw.chromium.launch(headless=True)
            try:
                page = await browser.new_page()
                await page.route("**/*", lambda route: route.abort())
                buttons = "".join(f'<button class="chairActive" n="{i}">{i}</button>' for i in range(8, 14))
                await page.set_content('<div class="seatRow" id="row1">' + buttons + '</div><button id="submit">Submit</button>')
                await page.evaluate("""() => {
                    window.seatClicks = 0; window.submitClicks = 0;
                    document.querySelectorAll('.chairActive').forEach(el => el.addEventListener('click', () => window.seatClicks++));
                    document.querySelector('#submit').addEventListener('click', () => window.submitClicks++);
                }""")
                seat = SeatConfig(row_from=1, row_to=1, group_size=2, groups_to_click=1,
                    seat_from=8, seat_to=13, scan_interval_ms=30,
                    auto_submit=auto_submit, submit_selector="#submit", before_submit_delay_ms=300)
                injector = JSInjector(page)
                assert await injector.inject_scanner(seat)
                if cancel:
                    assert await injector.stop_scanner()
                await page.wait_for_timeout(500)
                assert await page.evaluate("[seatClicks, submitClicks]") == [2, expected]
                await injector.start_scanner()
                await page.wait_for_timeout(400)
                assert await page.evaluate("[seatClicks, submitClicks]") == [2, expected]
            finally:
                await browser.close()
    asyncio.run(run())
