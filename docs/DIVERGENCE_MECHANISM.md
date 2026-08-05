# 🔬 مکانیزم تشخیص واگرایی RSI — توضیح فنی کامل

---

## مرحله ۱: دریافت داده (Data Fetching)

برای هر نماد و تایم‌فریم، **۱۲۰ کندل اخیر** (`CANDLE_COUNT = 120`) از yfinance دریافت می‌شه.

مثال: `EURUSD` در تایم‌فریم `M15` → ۱۲۰ کندل ۱۵ دقیقه‌ای (≈ ۳۰ ساعت اخیر)

هر کندل شامل: `open`, `high`, `low`, `close`, `volume`

📎 کد: [mt5_fetcher.py](../data/mt5_fetcher.py)

---

## مرحله ۲: محاسبه RSI (دوره ۱۴)

فرمول **Wilder RSI** روی ستون `close` اجرا می‌شه:

```
delta = close[i] - close[i-1]         # تغییر قیمت هر کندل
gain  = max(delta, 0)                  # سودها
loss  = max(-delta, 0)                 # ضررها

avg_gain = EMA(gain, period=14)        # میانگین متحرک نمایی سود
avg_loss = EMA(loss, period=14)        # میانگین متحرک نمایی ضرر

RS  = avg_gain / avg_loss
RSI = 100 - (100 / (1 + RS))
```

خروجی: ستون `rsi` به DataFrame اضافه می‌شه (مقدار بین ۰ تا ۱۰۰)

📎 کد: [rsi.py](../analysis/rsi.py)

---

## مرحله ۳: پیدا کردن پیوت‌ها (قله‌ها و دره‌ها)

از تابع `argrelextrema` کتابخانه **SciPy** استفاده می‌شه:

```python
from scipy.signal import argrelextrema

peaks   = argrelextrema(price, np.greater_equal, order=5)  # قله‌ها
troughs = argrelextrema(price, np.less_equal,    order=5)  # دره‌ها
```

### پارامتر `order = 5` (حساسیت پیوت)

یعنی هر نقطه باید از **۵ کندل قبل** و **۵ کندل بعد** خودش بزرگتر (قله) یا کوچکتر (دره) باشه تا پیوت حساب بشه.

```
مثال: order=5 روی ۱۲۰ کندل

کندل شماره:   1  2  3  4  5  [6]  7  8  9  10  11
قیمت:         ↗  ↗  ↗  ↗  ↗  🔺  ↘  ↘  ↘  ↘   ↘
                              ↑
                          این یک قله است
                     (از ۵ کندل قبل و بعدش بالاتره)
```

> [!NOTE]
> عدد `order` بزرگتر = پیوت‌های کمتر و قوی‌تر  
> عدد `order` کوچکتر = پیوت‌های بیشتر و حساس‌تر

📎 کد: [divergence.py L81-L90](../analysis/divergence.py#L81-L90)

---

## مرحله ۴: مقایسه پیوت‌ها برای واگرایی

فقط **۳ پیوت اخیر** بررسی می‌شن (`MAX_PIVOT_LOOKBACK = 3`).

هر **جفت پیوت** (A = قدیمی‌تر، B = جدیدتر) مقایسه می‌شه:

### ۴ نوع واگرایی:

```mermaid
graph TD
    subgraph Regular["واگرایی معمولی (Regular) — سیگنال بازگشت"]
        RB["🟢 Regular Bullish<br/>قیمت: Lower Low ↓<br/>RSI: Higher Low ↑<br/>→ بازگشت صعودی"]
        RBR["🔴 Regular Bearish<br/>قیمت: Higher High ↑<br/>RSI: Lower High ↓<br/>→ بازگشت نزولی"]
    end
    subgraph Hidden["واگرایی مخفی (Hidden) — سیگنال ادامه روند"]
        HB["🟢 Hidden Bullish<br/>قیمت: Higher Low ↑<br/>RSI: Lower Low ↓<br/>→ ادامه صعود"]
        HBR["🔴 Hidden Bearish<br/>قیمت: Lower High ↓<br/>RSI: Higher High ↑<br/>→ ادامه نزول"]
    end
```

### مثال عددی — Regular Bullish:

```
            نقطه A (کندل ۸۰)        نقطه B (کندل ۱۰۵)
            ─────────────────        ──────────────────
قیمت:      1.0850                    1.0820  ← Lower Low ↓
RSI:       28.5                      32.1    ← Higher Low ↑
```

- قیمت B < قیمت A (کف پایین‌تر زد)
- RSI B > RSI A (کف بالاتر زد)
- **نتیجه:** واگرایی صعودی معمولی → احتمال بازگشت صعودی

### شرط‌های کد:

| نوع | شرط قیمت | شرط RSI | تابع |
|-----|----------|---------|------|
| Regular Bullish | `price_b < price_a` | `rsi_b > rsi_a` | [detect_regular_bullish](../analysis/divergence.py#L97-L127) |
| Regular Bearish | `price_b > price_a` | `rsi_b < rsi_a` | [detect_regular_bearish](../analysis/divergence.py#L130-L159) |
| Hidden Bullish | `price_b > price_a` | `rsi_b < rsi_a` | [detect_hidden_bullish](../analysis/divergence.py#L162-L191) |
| Hidden Bearish | `price_b < price_a` | `rsi_b > rsi_a` | [detect_hidden_bearish](../analysis/divergence.py#L194-L223) |

> [!IMPORTANT]
> **Regular:** قله‌ها/دره‌های **قیمت** مقایسه می‌شن (هر دو روی قیمت)  
> **Hidden:** هم قله/دره قیمت و هم RSI، ولی با جهت **مخالف** حرکت می‌کنن  
> تفاوت Regular Bullish و Hidden Bullish: هر دو دره‌ها رو بررسی می‌کنن، اما جهت حرکت قیمت و RSI عکسه.

---

## مرحله ۵: فیلترینگ (چه سیگنال‌هایی ارسال نمی‌شن)

### ۵.۱ فیلتر نوع واگرایی
کاربر در تنظیمات انتخاب می‌کنه: `regular`، `hidden`، یا هر دو.  
پیش‌فرض: **فقط hidden**

### ۵.۲ فیلتر سیگنال قدیمی (Stale)
اگر نقطه B خیلی عقب باشه، یعنی سیگنال مربوط به ساعت‌ها/روزهای پیشه:

| تایم‌فریم | نقطه B باید در ... کندل اخیر باشه | ≈ بازه زمانی |
|-----------|--------------------------------------|-------------|
| M5 | ۲۰ کندل اخیر | ≈ ۱.۵ ساعت |
| M15 | ۱۶ کندل اخیر | ≈ ۴ ساعت |
| H1 | ۸ کندل اخیر | ≈ ۸ ساعت |
| H4 | ۶ کندل اخیر | ≈ ۲۴ ساعت |

### ۵.۳ فیلتر تکراری (Cooldown)
هر سیگنال یکتا (نماد + تایم‌فریم + نوع + ایندکس نقطه B) فقط **یک‌بار در ۶۰ دقیقه** ارسال می‌شه.

📎 کد: [scanner.py](../scheduler/scanner.py)

---

## خلاصه جریان کامل (Pipeline)

```mermaid
flowchart LR
    A["📥 دریافت ۱۲۰ کندل<br/>yfinance"] --> B["📈 محاسبه RSI(14)<br/>Wilder EMA"]
    B --> C["🔍 تشخیص پیوت‌ها<br/>SciPy argrelextrema<br/>order=5"]
    C --> D["⚖️ مقایسه جفت پیوت‌ها<br/>۳ پیوت اخیر"]
    D --> E{"واگرایی<br/>یافت شد؟"}
    E -- بله --> F["🔮 فیلتر نوع<br/>regular/hidden"]
    F --> G["⏳ فیلتر تازگی<br/>سیگنال قدیمی نباشه"]
    G --> H["🔁 فیلتر تکراری<br/>cooldown 60 min"]
    H --> I["📨 ارسال سیگنال<br/>تلگرام"]
    E -- خیر --> J["⏭️ نماد بعدی"]
```

---

## پارامترهای کلیدی (قابل تنظیم)

| پارامتر | مقدار فعلی | فایل | توضیح |
|---------|------------|------|-------|
| `RSI_PERIOD` | 14 | config.py | دوره RSI |
| `CANDLE_COUNT` | 120 | config.py | تعداد کندل برای آنالیز |
| `PIVOT_ORDER` | 5 | config.py | حساسیت پیوت (بزرگتر = پیوت کمتر و قوی‌تر) |
| `MAX_PIVOT_LOOKBACK` | 3 | config.py | چند پیوت اخیر بررسی بشه |
| `SCAN_INTERVAL_SECONDS` | 60 | config.py | فاصله بین اسکن‌های خودکار |
| `SIGNAL_COOLDOWN_MINUTES` | 60 | config.py | حداقل فاصله بین سیگنال تکراری |
