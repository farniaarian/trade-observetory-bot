# 📖 راهنمای کامل راه‌اندازی بات واگرایی RSI فارکس

---

## مرحله ۱: ساخت بات تلگرام از BotFather

۱. در تلگرام سرچ کن: **@BotFather**
۲. روی **Start** بزن
۳. دستور بزن: `/newbot`
۴. یک **اسم** برای بات بذار (مثلاً: `Forex Divergence Bot`)
۵. یک **یوزرنیم** بذار (باید به `bot` ختم بشه، مثلاً: `my_forex_div_bot`)
۶. BotFather یک **توکن** بهت می‌ده، مثل:

```
7123456789:AAHfiqksKZ8WmR2zMqEhVbLpLsG3456abcd
```

> ⚠️ **مهم:** این توکن رو ذخیره کن! بعداً لازمش داری.

---

## مرحله ۲: پیدا کردن Chat ID تلگرام

۱. در تلگرام سرچ کن: **@userinfobot**
۲. روی **Start** بزن
۳. عددی که جلوی `Id` نوشته شده، Chat ID توئه. مثلاً:

```
Id: 123456789
```

> 💡 **نکته:** اگر می‌خوای سیگنال‌ها به یک **گروه یا کانال** ارسال بشه:
> 1. بات رو به گروه/کانال اضافه کن
> 2. بات رو **ادمین** کن
> 3. یک پیام بفرست و از API تلگرام Chat ID گروه رو بگیر (معمولاً عدد منفی هست مثل `-1001234567890`)

---

## مرحله ۳: تنظیم فایل `.env`

فایل `.env` در ریشه پروژه رو باز کن و مقادیر رو جایگزین کن:

```env
# ===== Telegram Bot Settings =====
TELEGRAM_BOT_TOKEN=7123456789:AAHfiqksKZ8WmR2zMqEhVbLpLsG3456abcd
TELEGRAM_CHAT_ID=123456789

# ===== Data Source =====
DATA_SOURCE=yfinance
```

> 🔴 **هشدار:** فایل `.env` رو هرگز در گیت‌هاب یا جای عمومی آپلود نکن! توکن بات محرمانه‌ست.

---

## مرحله ۴: اجرا روی کامپیوتر شخصی (تست)

### پیش‌نیاز
- Python 3.10 یا بالاتر نصب باشه

### دستورات

```bash
# ۱. رفتن به پوشه پروژه
cd "/path/to/trade observetory bot"

# ۲. ساخت محیط مجازی
python3 -m venv venv

# ۳. فعال کردن محیط مجازی
source venv/bin/activate        # لینوکس / مک
# venv\Scripts\activate         # ویندوز

# ۴. نصب وابستگی‌ها
pip install -r requirements.txt

# ۵. اجرای بات
python main.py
```

اگر همه چیز درست باشه، خروجی مشابه این می‌بینی:

```
2026-08-04 15:30:00 │ INFO    │ __main__                  │ 📊 منبع داده: yfinance
2026-08-04 15:30:00 │ INFO    │ __main__                  │ ✅ yfinance نصب شده و آماده است.
2026-08-04 15:30:01 │ INFO    │ __main__                  │ 🤖 در حال راه‌اندازی بات تلگرام...
2026-08-04 15:30:01 │ INFO    │ __main__                  │ ✅ بات آماده است! در تلگرام /start بزنید.
```

حالا برو تلگرام و به بات خودت `/start` بزن! 🎉

---

## مرحله ۵: استفاده از بات در تلگرام

### دستورات اصلی

| دستور | کاربرد |
|--------|--------|
| `/start` | نمایش منوی اصلی + خوش‌آمدگویی |
| `/panel` یا `/menu` | نمایش پنل اصلی (بدون ریست تنظیمات) |
| `/settings` | تنظیمات نمادها، تایم‌فریم‌ها و نوع واگرایی |
| `/scan` | اسکن فوری همه نمادها |
| `/status` | وضعیت بات (فعال/غیرفعال) |
| `/cancel` | لغو عملیات |

### منوی تنظیمات ⚙️

از منوی اصلی روی **⚙️ تنظیمات** بزن:

```
📈 انتخاب نمادها        → فعال/غیرفعال کردن نمادها (✅/◻️)
⏰ انتخاب تایم‌فریم‌ها    → انتخاب M5, M15, H1, H4, D1
🔮 نوع واگرایی          → معمولی (Regular) / مخفی (Hidden) / هر دو
➕ افزودن نماد دلخواه    → تایپ نماد جدید (مثلاً EURCHF)
➖ حذف نماد دلخواه      → حذف نمادهای اضافه شده
▶️ شروع اسکن خودکار    → بات هر ۶۰ ثانیه اسکن می‌کنه
⏹ توقف اسکن خودکار     → متوقف کردن اسکن
```

### نمونه سیگنال دریافتی

```
🔔 واگرایی یافت شد!
━━━━━━━━━━━━━━━━━━━━━━━━━━━━

📊 نماد: EURUSD
⏰ تایم‌فریم: ۱ ساعته (H1)
🟢 نوع: واگرایی صعودی معمولی (Regular Bullish)

💰 قیمت:
  • نقطه ۱: 1.08500 (کندل ۱۵)
  • نقطه ۲: 1.08200 (کندل ۳) ↓ Lower Low

📉 RSI:
  • نقطه ۱: 28.5 (کندل ۱۵)
  • نقطه ۲: 35.2 (کندل ۳) ↑ Higher Low

🟢 سیگنال بازگشت صعودی
🕐 زمان: 2026-08-04 15:30:00
```

---

## مرحله ۶: دیپلوی ۲۴/۷ روی سرور لینوکسی

### روش ۱: Docker 🐳 (پیشنهادی)

#### پیش‌نیاز
- سرور لینوکسی (Ubuntu, Debian, CentOS, ...)
- Docker و Docker Compose نصب باشه

#### نصب Docker (اگر نداری)

```bash
# Ubuntu / Debian
sudo apt update
sudo apt install -y docker.io docker-compose-plugin

# فعال کردن Docker
sudo systemctl enable docker
sudo systemctl start docker

# اضافه کردن یوزر به گروه docker (تا بدون sudo کار کنه)
sudo usermod -aG docker $USER
# خروج و ورود مجدد یا:
newgrp docker
```

#### انتقال پروژه به سرور

```bash
# از گیت‌هاب
git clone https://github.com/ArianFR/trade-observetory-bot.git
cd trade-observetory-bot
```

#### تنظیم و اجرا

```bash
# ۱. تنظیم .env
nano .env
# توکن و Chat ID رو وارد کن، ذخیره کن (Ctrl+O, Enter, Ctrl+X)

# ۲. ساخت و اجرای کانتینر
docker compose up -d --build

# ۳. بررسی وضعیت
docker compose ps

# ۴. مشاهده لاگ‌ها (زنده)
docker compose logs -f

# ۵. توقف بات
docker compose down

# ۶. ری‌استارت بات
docker compose restart
```

> 💡 با `restart: always` در docker-compose، بات حتی بعد از ری‌استارت سرور **خودکار** بالا میاد!

#### آپدیت بات

```bash
cd ~/trade-observetory-bot
git pull
docker compose up -d --build
```

---

### روش ۲: systemd سرویس (بدون Docker)

```bash
# ۱. نصب پایتون و pip
sudo apt update
sudo apt install -y python3 python3-venv python3-pip

# ۲. انتقال پروژه به سرور و رفتن به پوشه
cd /home/user/forex-bot

# ۳. ساخت محیط مجازی و نصب
python3 -m venv venv
./venv/bin/pip install -r requirements.txt

# ۴. تنظیم .env
nano .env

# ۵. تست اجرا (مطمئن شو کار می‌کنه)
./venv/bin/python main.py
# Ctrl+C برای متوقف کردن
```

#### ساخت سرویس systemd

```bash
sudo nano /etc/systemd/system/forex-bot.service
```

این محتوا رو بذار (مسیرها رو عوض کن):

```ini
[Unit]
Description=Forex RSI Divergence Telegram Bot
After=network.target

[Service]
Type=simple
User=your_username
WorkingDirectory=/home/your_username/forex-bot
ExecStart=/home/your_username/forex-bot/venv/bin/python main.py
Restart=always
RestartSec=10
StandardOutput=journal
StandardError=journal

[Install]
WantedBy=multi-user.target
```

```bash
# فعال‌سازی و شروع
sudo systemctl daemon-reload
sudo systemctl enable forex-bot
sudo systemctl start forex-bot

# بررسی وضعیت
sudo systemctl status forex-bot

# مشاهده لاگ‌ها
journalctl -u forex-bot -f

# ری‌استارت
sudo systemctl restart forex-bot

# توقف
sudo systemctl stop forex-bot
```

---

## 🔧 تنظیمات پیشرفته

تنظیمات در فایل [`config.py`](../config.py) قابل تغییره:

| تنظیم | مقدار پیش‌فرض | توضیح |
|--------|:---:|--------|
| `RSI_PERIOD` | `14` | دوره RSI |
| `CANDLE_COUNT` | `120` | تعداد کندل برای آنالیز |
| `PIVOT_ORDER` | `5` | حساسیت تشخیص قله/دره (بزرگتر = فیلتر بیشتر) |
| `SCAN_INTERVAL_SECONDS` | `60` | فاصله اسکن خودکار (ثانیه) |
| `SIGNAL_COOLDOWN_MINUTES` | `60` | حداقل فاصله بین سیگنال تکراری (دقیقه) |

---

## ❓ عیب‌یابی

| مشکل | راه‌حل |
|------|--------|
| `TELEGRAM_BOT_TOKEN تنظیم نشده!` | فایل `.env` رو چک کن، توکن رو درست وارد کن |
| `yfinance نصب نیست!` | `pip install yfinance` رو اجرا کن |
| `داده‌ای دریافت نشد` | اینترنت سرور رو چک کن، یا نماد در yfinance وجود نداره |
| بات جواب نمی‌ده | مطمئن شو `/start` زدی و بات ران هست (`docker compose ps`) |
| سیگنال تکراری نمی‌فرسته | کولدان ۶۰ دقیقه‌ای فعاله — تنظیم `SIGNAL_COOLDOWN_MINUTES` رو کم کن |
