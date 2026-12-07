<div align="center">

# 🎫 IranConcert Scanner

Educational Playwright seating-map inspection, guarded browser lifecycle and manual order submission by default. Offline fixtures do not verify the live ticketing service.


<img src="https://img.shields.io/badge/python-3.10+-blue.svg">
<img src="https://img.shields.io/badge/playwright-1.x-green.svg">
<img src="https://img.shields.io/badge/license-MIT-blue.svg">
[![CI](https://github.com/dibbed/iranconcert_scanner/actions/workflows/ci.yml/badge.svg)](https://github.com/dibbed/iranconcert_scanner/actions/workflows/ci.yml)
<img src="https://img.shields.io/badge/status-educational-yellow.svg">

اسکنر خودکار برای سایت ایران کنسرت که صندلی‌های مورد نظرتون رو پیدا می‌کنه و رزرو می‌کنه.

</div>

---

## ✨ ویژگی‌ها

- 🤖 **اسکن خودکار** صندلی‌های متوالی و چسبیده
- 🎯 **انتخاب هوشمند** بهترین section
- استفاده از شناسه واقعی مرورگر به‌صورت پیش‌فرض
- 🍪 **مدیریت کوکی** برای حفظ session
- 📊 **Logging کامل** برای عیب‌یابی

---

## 🚀 نصب و راه‌اندازی

```bash
# کلون پروژه
git clone https://github.com/dibbed/iranconcert_scanner.git
cd iranconcert_scanner

# نصب وابستگی‌ها
pip install -r requirements.txt
python -m playwright install
```

---

## ⚙️ تنظیمات

فایل `config.py` رو ویرایش کنید:

```python
CONFIG = {
    "url": "https://www.iranconcert.com/concert/...",  # لینک کنسرت
    "datetime": "2025-01-15 20:00",                    # زمان کنسرت
    "headful": True,                                   # نمایش مرورگر
    "user_agent": None,                                # User Agent سفارشی (اختیاری)
    "cookies": [                                       # کوکی‌های لاگین
        {
            "name": "__arcsco",
            "value": "YOUR_ARCSCO_COOKIE_VALUE_HERE",
            "domain": ".iranconcert.com"
        }
    ],
    "seat_config": {
        "GROUP_SIZE": 3,
        "ROW_FROM": 1,
        "ROW_TO": 35,
        "SEAT_FROM": 8,
        "SEAT_TO": 31,
        "AUTO_SUBMIT": False
    }
}
```

### تنظیمات محلی و ایمنی

از `config.local.json` (در Git نادیده گرفته می‌شود) یا `--config` برای تنظیمات محلی استفاده کنید. فقط فایل Python مورداعتماد خودتان را بارگذاری کنید. کوکی‌های واقعی را در Git ذخیره نکنید. مرورگر از پروفایل محلی `.browser-profile/` استفاده می‌کند. فقط آدرس HTTPS متعلق به سرویس پذیرفته می‌شود.

ثبت سفارش خودکار به‌صورت پیش‌فرض غیرفعال است؛ انتخاب صندلی نیز پس از رسیدن به حد مشخص متوقف می‌شود. هیچ کلیک یا رزروی تأیید موفقیت محسوب نمی‌شود. نتیجه را در خود سایت بررسی کنید. استفاده فقط با رعایت قوانین پلتفرم و مجوز لازم است.

---

## ▶️ استفاده

```bash
# روش پیشنهادی (با کنترل رنگی)
python start.py

# یا اجرای نسخه جدیدتر
python -m src.main
```

---

## 🎮 کنترل Scanner

بعد از اجرا، ترمینال کنترل رنگی زیر رو نشون می‌ده:

```
🎮 SCANNER CONTROL PANEL
Commands:
  [s] - 🛑 Stop Scanner
  [r] - ▶️  Restart Scanner
  [c] - 🧹 Clear Memory
  [h] - ❓ Show Help
  [q] - 🚪 Quit Program
```

---

## 🛠️ عیب‌یابی

### 🎯 صندلی‌ها شناسایی نمی‌شن:

```python
"debug": True
```

### ⏱ خطای Timeout:

```python
"timing": {
    "retries": 5,
    "retry_sleep_ms": 2000
}
```

### 🧭 تغییر User Agent:

```python
"user_agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)..."
# یا بذارید None بمونه برای انتخاب تصادفی
```

### 📄 مشاهده لاگ‌ها:

```bash
tail -f logs/scanner_*.log
```

---

## ⚠️ هشدار قانونی

> **این پروژه فقط برای اهداف آموزشی ساخته شده است.**
> **مسئولیت هرگونه استفاده عملی از آن، به‌عهده کاربر است.**

---

<div align="center">

👨‍💻 **نویسنده:** [dibbed](https://github.com/dibbed)
⭐️ اگه پروژه واست مفید بود، یه ستاره بده! ❤️

</div>
## تست

```bash
python -m pytest -ra
python -m playwright install chromium
# TEST_BROWSER=1 برای تست مرورگر محلی (در PowerShell: $env:TEST_BROWSER='1')
python -m pytest -ra
```

تست‌ها از Mock و صفحه HTML محلی استفاده می‌کنند و به حساب، کنسرت یا پرداخت واقعی متصل نمی‌شوند. CI مرورگر محلی را اجرا می‌کند. ساختار و قوانین فعلی سرویس به‌صورت زنده تأیید نشده‌اند.

[Start here: use cases, examples and limitations](docs/START_HERE.md)

## Layout safety

Unknown or ambiguous seat layouts, duplicate row/seat identifiers, invalid seat attributes and ambiguous submit controls fail closed. Seat availability is checked again immediately before interaction. This reduces unsafe actions but does not establish compatibility with the current live website. Automatic submission remains disabled by default; review any action manually and respect the site's terms.

See [local validation evidence](docs/VALIDATION_20261207.md).
