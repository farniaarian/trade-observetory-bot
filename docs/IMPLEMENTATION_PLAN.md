# بات تلگرامی تشخیص واگرایی RSI فارکس — طرح پیاده‌سازی

## هدف
ساخت یک بات تلگرامی پایتون که به‌صورت لایو نمادهای انتخابی فارکس را در تایم‌فریم‌های مختلف بررسی کرده، واگرایی‌های معمولی و مخفی بین نمودار قیمت و RSI را شناسایی و از طریق تلگرام اطلاع‌رسانی کند.

## پیش‌نیازها

- **Python 3.10+** نصب باشد
- **توکن بات تلگرام** از @BotFather دریافت شده باشد
- **Chat ID** تلگرام خود را بدانید
- اینترنت فعال (برای دریافت داده از yfinance)

## معماری کلی

```mermaid
graph TD
    A["yfinance / MT5"] -->|OHLC Data| B["Data Fetcher"]
    B --> C["RSI Calculator"]
    C --> D["Divergence Detector"]
    D -->|Signal Found| E["Telegram Bot"]
    E -->|Alert Message| F["User"]
    F -->|Commands| E
    E -->|Config| G["Settings Manager"]
    G -->|Symbols & Timeframes| B
```

## ساختار پروژه

```
trade-observetory-bot/
├── config.py              # تنظیمات اصلی (توکن، chat_id, نمادهای پیش‌فرض)
├── main.py                # نقطه شروع برنامه
├── bot/
│   ├── __init__.py
│   ├── handlers.py        # هندلرهای دستورات تلگرام (start, panel, settings, scan)
│   └── keyboards.py       # کیبوردهای تعاملی تلگرام
├── data/
│   ├── __init__.py
│   ├── mt5_fetcher.py     # دریافت داده OHLC (yfinance + MT5 fallback)
│   └── settings_storage.py # ذخیره‌سازی پایدار تنظیمات کاربر (JSON)
├── analysis/
│   ├── __init__.py
│   ├── rsi.py             # محاسبه RSI
│   └── divergence.py      # تشخیص واگرایی معمولی و مخفی
├── scheduler/
│   ├── __init__.py
│   └── scanner.py         # اسکنر دوره‌ای نمادها
├── docs/
│   ├── SETUP_GUIDE.md     # راهنمای کامل راه‌اندازی
│   ├── DIVERGENCE_MECHANISM.md  # توضیح فنی مکانیزم واگرایی
│   └── IMPLEMENTATION_PLAN.md   # این فایل
├── Dockerfile
├── docker-compose.yml
├── requirements.txt
├── .env                   # متغیرهای محیطی (توکن‌ها — در git نیست)
└── README.md
```

---

## کامپوننت‌ها

### کامپوننت ۱: تنظیمات و پیکربندی

#### [`config.py`](../config.py)
- لیست نمادهای پیش‌فرض فارکس (NZDJPY, EURUSD, GBPCHF, AUDCAD, EURGBP, XAUUSD, COPPER)
- تایم‌فریم‌های قابل انتخاب (M5, M15, M30, H1, H4, D1)
- تایم‌فریم‌های پیش‌فرض: M15, H1
- انواع واگرایی قابل انتخاب: regular (معمولی) / hidden (مخفی)
- نوع واگرایی پیش‌فرض: hidden (مخفی)
- دوره RSI (پیش‌فرض: ۱۴)
- تعداد کندل‌ها برای آنالیز (پیش‌فرض: ۱۲۰)
- فاصله زمانی اسکن (پیش‌فرض: ۶۰ ثانیه)
- مپینگ نمادها به فرمت yfinance (با fallback برای طلا و مس)

#### [`.env`](../.env) (نمونه)
```env
TELEGRAM_BOT_TOKEN=YOUR_BOT_TOKEN_HERE
TELEGRAM_CHAT_ID=YOUR_CHAT_ID_HERE
DATA_SOURCE=yfinance
```

---

### کامپوننت ۲: دریافت داده

#### [`data/mt5_fetcher.py`](../data/mt5_fetcher.py)
- تابع `fetch_ohlc(symbol, timeframe, count)` — دریافت داده‌های OHLC به‌صورت DataFrame پانداس
- پشتیبانی از **yfinance** (همه پلتفرم‌ها) و **MetaTrader 5** (فقط ویندوز)
- سیستم **fallback تیکر** برای کامودیتی‌ها:
  - XAUUSD: `GC=F` → `GLD`
  - COPPER: `HG=F` → `CPER` → `COPX`
- ستون‌ها: `time`, `open`, `high`, `low`, `close`, `volume`
- مدیریت خطا در صورت عدم دسترسی به داده

#### [`data/settings_storage.py`](../data/settings_storage.py)
- ذخیره‌سازی پایدار تنظیمات کاربر در فایل JSON
- شامل: نمادها، تایم‌فریم‌ها، نوع واگرایی، نمادهای دلخواه، وضعیت اسکن خودکار

---

### کامپوننت ۳: آنالیز تکنیکال

#### [`analysis/rsi.py`](../analysis/rsi.py)
- تابع `calculate_rsi(df, period=14)` — محاسبه RSI با فرمول Wilder EMA
- خروجی: ستون `rsi` اضافه شده به DataFrame

#### [`analysis/divergence.py`](../analysis/divergence.py)
- `find_peaks(series, order=5)` — پیدا کردن قله‌ها با `scipy.signal.argrelextrema`
- `find_troughs(series, order=5)` — پیدا کردن دره‌ها
- ۴ نوع واگرایی:

| نوع | تابع | شرط قیمت | شرط RSI | سیگنال |
|-----|-------|----------|---------|--------|
| Regular Bullish | `detect_regular_bullish()` | Lower Low | Higher Low | بازگشت صعودی |
| Regular Bearish | `detect_regular_bearish()` | Higher High | Lower High | بازگشت نزولی |
| Hidden Bullish | `detect_hidden_bullish()` | Higher Low | Lower Low | ادامه صعود |
| Hidden Bearish | `detect_hidden_bearish()` | Lower High | Higher High | ادامه نزول |

- `scan_all_divergences(df)` — اجرای همه بررسی‌ها و برگرداندن لیست واگرایی‌های یافت شده

---

### کامپوننت ۴: بات تلگرام (تعاملی)

#### [`bot/keyboards.py`](../bot/keyboards.py)
- `main_menu_keyboard()` — منوی اصلی: [🔍 اسکن فوری] [📊 وضعیت] [⚙️ تنظیمات]
- `symbols_keyboard(selected)` — لیست نمادها با چک‌باکس (✅/◻️)
- `timeframes_keyboard(selected)` — لیست تایم‌فریم‌ها با چک‌باکس
- `divergence_types_keyboard(selected)` — انتخاب نوع واگرایی (معمولی/مخفی)
- `settings_keyboard()` — تنظیمات: نمادها، تایم‌فریم‌ها، نوع واگرایی، اسکن خودکار
- `custom_symbols_keyboard()` — لیست نمادهای دلخواه برای حذف

#### [`bot/handlers.py`](../bot/handlers.py)
- `/start` — خوش‌آمدگویی + نمایش منوی اصلی
- `/panel` یا `/menu` — نمایش پنل اصلی بدون ریست تنظیمات
- `/settings` — نمایش تنظیمات فعلی
- `/scan` — اسکن فوری تمام نمادها و تایم‌فریم‌ها
- `/status` — وضعیت اسکنر (فعال/غیرفعال، آخرین اسکن)
- Callback handlers برای دکمه‌های اینلاین
- افزودن/حذف نماد دلخواه
- ذخیره‌سازی پایدار تنظیمات کاربر

---

### کامپوننت ۵: اسکنر دوره‌ای

#### [`scheduler/scanner.py`](../scheduler/scanner.py)
- کلاس `DivergenceScanner`:
  - `start()` — شروع اسکن دوره‌ای با `asyncio` loop
  - `stop()` — توقف اسکن
  - `scan_once(symbols, timeframes, divergence_types)` — یک‌بار اسکن
- فیلتر نوع واگرایی (regular/hidden)
- فیلتر سیگنال‌های قدیمی (بر اساس تازگی کندل)
- جلوگیری از ارسال سیگنال تکراری (cooldown ۶۰ دقیقه)
- لاگینگ

---

### کامپوننت ۶: دیپلوی

#### [`Dockerfile`](../Dockerfile)
- ایمیج Python 3.12 slim
- نصب وابستگی‌ها و کپی سورس

#### [`docker-compose.yml`](../docker-compose.yml)
- سرویس `forex-bot` با `restart: always`
- Volume برای لاگ‌ها
- بارگذاری `.env`

---

## فرمت پیام سیگنال

```
🔔 واگرایی یافت شد!
━━━━━━━━━━━━━━━━━━━━━━━━━━━━

📊 نماد: EURUSD
⏰ تایم‌فریم: ۱ ساعته (H1)
🟢 نوع: واگرایی صعودی مخفی (Hidden Bullish)

💰 قیمت:
  • نقطه ۱: 1.08500 (کندل ۸۰)
  • نقطه ۲: 1.08700 (کندل ۱۰۵) ↑ Higher Low

📉 RSI:
  • نقطه ۱: 32.1 (کندل ۸۰)
  • نقطه ۲: 28.5 (کندل ۱۰۵) ↓ Lower Low

🟢 سیگنال ادامه روند صعودی
🕐 زمان: 2026-08-04 16:30:00
```

---

## Verification Plan

### تست‌های خودکار
```bash
# تست محاسبه RSI
python -c "from analysis.rsi import calculate_rsi; print('RSI OK')"

# تست تشخیص واگرایی با داده نمونه
python -c "from analysis.divergence import scan_all_divergences; print('Divergence OK')"
```

### تست دستی
1. اجرای بات و ارسال `/start` در تلگرام
2. انتخاب نمادها و تایم‌فریم‌ها از منو
3. انتخاب نوع واگرایی (Regular / Hidden)
4. اجرای اسکن فوری و بررسی نتایج
5. فعال کردن اسکن خودکار و انتظار برای دریافت سیگنال
6. تست `/panel` — اطمینان از عدم ریست تنظیمات
