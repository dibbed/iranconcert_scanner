# -*- coding: utf-8 -*-
"""
Configuration Settings
تنظیمات و مدل‌های پیکربندی پروژه

این فایل شامل dataclass ها و تنظیمات پیش‌فرض هست
"""

from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional
from urllib.parse import urlparse


def is_allowed_url(url: str) -> bool:
    if not isinstance(url, str):
        return False
    try:
        parsed = urlparse(url)
        host = parsed.hostname or ""
        return (
            parsed.scheme == "https"
            and (host == "iranconcert.com" or host.endswith(".iranconcert.com"))
            and not parsed.username and not parsed.password
            and parsed.port in (None, 443)
        )
    except ValueError:
        return False


@dataclass
class TimingConfig:
    """
    تنظیمات زمان‌بندی و تاخیرها

    این کلاس تمام timing های مربوط به عملیات مختلف رو نگه می‌داره
    """

    after_nav_ms: int = 700
    after_datetime_click_ms: int = 900
    before_section_action_ms: int = 600
    post_section_action_ms: int = 1300
    retries: int = 2
    retry_sleep_ms: int = 1000


@dataclass
class SeatConfig:
    """
    تنظیمات مربوط به اسکن صندلی‌ها

    این کلاس تمام پارامترهای JavaScript scanner رو شامل می‌شه
    """

    row_from: int = 1
    row_to: int = 35
    group_size: int = 3
    groups_to_click: int = 1
    aisle_margin_px: int = 10
    scan_interval_ms: int = 150
    seat_from: Optional[int] = 8
    seat_to: Optional[int] = 31
    require_strict_adjacent: bool = True
    avoid_overlap_in_scan: bool = True
    auto_submit: bool = False
    submit_selector: Optional[str] = None
    before_submit_delay_ms: int = 400

    def to_dict(self) -> Dict[str, Any]:
        """تبدیل به dictionary برای JavaScript"""
        return {
            "ROW_FROM": self.row_from,
            "ROW_TO": self.row_to,
            "GROUP_SIZE": self.group_size,
            "GROUPS_TO_CLICK": self.groups_to_click,
            "AISLE_MARGIN_PX": self.aisle_margin_px,
            "SCAN_INTERVAL_MS": self.scan_interval_ms,
            "SEAT_FROM": self.seat_from,
            "SEAT_TO": self.seat_to,
            "REQUIRE_STRICT_ADJACENT": self.require_strict_adjacent,
            "AVOID_OVERLAP_IN_SCAN": self.avoid_overlap_in_scan,
            "AUTO_SUBMIT": self.auto_submit,
            "SUBMIT_SELECTOR": self.submit_selector,
            "BEFORE_SUBMIT_DELAY_MS": self.before_submit_delay_ms,
        }


@dataclass
class CookieConfig:
    """
    تنظیمات یک کوکی

    این کلاس اطلاعات یک کوکی رو نگه می‌داره
    """

    name: str
    value: str
    domain: str = ".iranconcert.com"
    path: str = "/"
    http_only: bool = True
    secure: bool = True
    same_site: str = "Lax"

    def to_dict(self) -> Dict[str, Any]:
        """تبدیل به dictionary برای playwright"""
        return {
            "name": self.name,
            "value": self.value,
            "domain": self.domain,
            "path": self.path,
            "httpOnly": self.http_only,
            "secure": self.secure,
            "sameSite": self.same_site,
        }


@dataclass
class ConfigModel:
    """
    مدل اصلی تنظیمات پروژه

    این کلاس تمام تنظیمات پروژه رو در یک جا نگه می‌داره
    """

    # تنظیمات اصلی
    url: str = ""
    datetime: str = ""
    headful: bool = True
    debug: bool = False
    use_persistent: bool = True

    # کوکی‌ها
    cookies: List[CookieConfig] = field(default_factory=list)

    # اولویت‌های سکشن
    section_preferences: List[str] = field(default_factory=list)

    # تنظیمات صندلی
    seat_config: SeatConfig = field(default_factory=SeatConfig)

    # تنظیمات زمان‌بندی
    timing: TimingConfig = field(default_factory=TimingConfig)

    # تنظیمات اضافی
    user_agent: Optional[str] = None
    log_level: str = "INFO"
    log_file: Optional[str] = None

    def validate(self) -> List[str]:
        """
        اعتبارسنجی تنظیمات

        Returns:
            لیست خطاهای validation (خالی اگه همه چی درست باشه)
        """
        from ..utils.helpers import is_valid_datetime_format
        errors = []
        if not is_allowed_url(self.url):
            errors.append("URL must be HTTPS on iranconcert.com")
        if not is_valid_datetime_format(self.datetime):
            errors.append("Datetime must be a valid YYYY-MM-DD HH:MM value")
        for key in ("headful", "debug", "use_persistent"):
            if type(getattr(self, key)) is not bool:
                errors.append(f"{key} must be a boolean")
        seat = self.seat_config
        for key in ("row_from", "row_to", "group_size", "groups_to_click", "scan_interval_ms"):
            value = getattr(seat, key)
            if type(value) is not int or value < 1:
                errors.append(f"{key} must be a positive integer")
        if type(seat.row_from) is int and type(seat.row_to) is int and seat.row_to < seat.row_from:
            errors.append("row_to must be >= row_from")
        for key in ("seat_from", "seat_to"):
            value = getattr(seat, key)
            if value is not None and (type(value) is not int or value < 1):
                errors.append(f"{key} must be a positive integer or null")
        if type(seat.seat_from) is int and type(seat.seat_to) is int and seat.seat_to < seat.seat_from:
            errors.append("seat_to must be >= seat_from")
        for key in ("aisle_margin_px", "before_submit_delay_ms"):
            value = getattr(seat, key)
            if type(value) is not int or value < 0:
                errors.append(f"{key} must be a nonnegative integer")
        for key in ("require_strict_adjacent", "avoid_overlap_in_scan", "auto_submit"):
            if type(getattr(seat, key)) is not bool:
                errors.append(f"{key} must be a boolean")
        for key, value in vars(self.timing).items():
            if type(value) is not int or value < 0:
                errors.append(f"timing.{key} must be a nonnegative integer")
        if not isinstance(self.section_preferences, list) or not all(isinstance(x, str) for x in self.section_preferences):
            errors.append("section_preferences must be a list of strings")
        for cookie in self.cookies:
            if not isinstance(cookie.name, str) or not cookie.name or not isinstance(cookie.value, str) or not cookie.value:
                errors.append("Cookie name/value must be nonempty strings")
            domain = cookie.domain.lstrip(".") if isinstance(cookie.domain, str) else ""
            if domain and not is_allowed_url("https://" + domain):
                errors.append("Cookie domain must belong to iranconcert.com")
            if cookie.same_site not in ("Strict", "Lax", "None"):
                errors.append("Invalid cookie sameSite")
            if cookie.same_site == "None" and not cookie.secure:
                errors.append("SameSite=None requires secure cookies")
        return errors


# تنظیمات پیش‌فرض
DEFAULT_CONFIG = ConfigModel(
    url="https://www.iranconcert.com/",
    datetime="2025-01-01 20:00",
    headful=True,
    debug=False,
    use_persistent=True,
    cookies=[],
    section_preferences=[],
    seat_config=SeatConfig(),
    timing=TimingConfig(),
    log_level="INFO",
)


def create_cookie_from_dict(cookie_dict: Dict[str, Any]) -> CookieConfig:
    """
    ایجاد CookieConfig از dictionary

    این تابع برای تبدیل کوکی‌های config.py قدیمی به فرمت جدید هست

    Args:
        cookie_dict: dictionary شامل اطلاعات کوکی

    Returns:
        CookieConfig instance
    """
    return CookieConfig(
        name=cookie_dict.get("name", ""),
        value=cookie_dict.get("value", ""),
        domain=cookie_dict.get("domain", ".iranconcert.com"),
        path=cookie_dict.get("path", "/"),
        http_only=cookie_dict.get("httpOnly", True),
        secure=cookie_dict.get("secure", True),
        same_site=cookie_dict.get("sameSite", "Lax"),
    )


def create_seat_config_from_dict(seat_dict: Dict[str, Any]) -> SeatConfig:
    """
    ایجاد SeatConfig از dictionary

    Args:
        seat_dict: dictionary شامل تنظیمات صندلی

    Returns:
        SeatConfig instance
    """
    return SeatConfig(
        row_from=seat_dict.get("ROW_FROM", 1),
        row_to=seat_dict.get("ROW_TO", 35),
        group_size=seat_dict.get("GROUP_SIZE", 3),
        groups_to_click=seat_dict.get("GROUPS_TO_CLICK", 1),
        aisle_margin_px=seat_dict.get("AISLE_MARGIN_PX", 10),
        scan_interval_ms=seat_dict.get("SCAN_INTERVAL_MS", 150),
        seat_from=seat_dict.get("SEAT_FROM"),
        seat_to=seat_dict.get("SEAT_TO"),
        require_strict_adjacent=seat_dict.get("REQUIRE_STRICT_ADJACENT", True),
        avoid_overlap_in_scan=seat_dict.get("AVOID_OVERLAP_IN_SCAN", True),
        auto_submit=seat_dict.get("AUTO_SUBMIT", False),
        submit_selector=seat_dict.get("SUBMIT_SELECTOR"),
        before_submit_delay_ms=seat_dict.get("BEFORE_SUBMIT_DELAY_MS", 400),
    )


def create_timing_config_from_dict(timing_dict: Dict[str, Any]) -> TimingConfig:
    """
    ایجاد TimingConfig از dictionary

    Args:
        timing_dict: dictionary شامل تنظیمات زمان‌بندی

    Returns:
        TimingConfig instance
    """
    return TimingConfig(
        after_nav_ms=timing_dict.get("after_nav_ms", 700),
        after_datetime_click_ms=timing_dict.get("after_datetime_click_ms", 900),
        before_section_action_ms=timing_dict.get("before_section_action_ms", 600),
        post_section_action_ms=timing_dict.get("post_section_action_ms", 1300),
        retries=timing_dict.get("retries", 2),
        retry_sleep_ms=timing_dict.get("retry_sleep_ms", 1000),
    )
