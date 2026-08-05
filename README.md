# 🤖 بات تشخیص واگرایی RSI فارکس

بات تلگرامی برای تشخیص واگرایی بین نمودار قیمت و اندیکاتور RSI در نمادهای فارکس.

## ✨ قابلیت‌ها

- ✅ تشخیص **واگرایی معمولی** (صعودی و نزولی)
- ✅ تشخیص **واگرایی مخفی** (صعودی و نزولی)
- ✅ **سیستم امتیازدهی اعتبار** — فقط واگرایی‌های با اعتبار بالای ۵۰٪ نمایش داده می‌شن
- ✅ **منوی تعاملی** تلگرام با دکمه‌های اینلاین
- ✅ انتخاب نمادها، تایم‌فریم‌ها و **نوع واگرایی** از داخل تلگرام
- ✅ **افزودن و حذف نماد دلخواه**
- ✅ اسکن فوری و **اسکن خودکار** دوره‌ای
- ✅ جلوگیری از ارسال سیگنال تکراری و قدیمی
- ✅ **فالبک خودکار** برای تیکرهای کامودیتی (طلا، مس)

## 📚 مستندات

- [📖 راهنمای کامل راه‌اندازی](docs/SETUP_GUIDE.md)
- [🔬 مکانیزم تشخیص واگرایی](docs/DIVERGENCE_MECHANISM.md)
- [📋 طرح پیاده‌سازی](docs/IMPLEMENTATION_PLAN.md)
- [🌐 English Documentation (English README)](README_EN.md)

## 📋 پیش‌نیازها

- Python 3.10+
- توکن بات تلگرام (از [@BotFather](https://t.me/BotFather))
- Chat ID تلگرام

## 🚀 نصب و راه‌اندازی

### ۱. نصب وابستگی‌ها

```bash
pip install -r requirements.txt
```

### ۲. تنظیم فایل `.env`

فایل `.env` رو ویرایش کنید و توکن و Chat ID رو وارد کنید:

```env
TELEGRAM_BOT_TOKEN=123456:ABC-DEF...
TELEGRAM_CHAT_ID=123456789
DATA_SOURCE=yfinance
```

### ۳. اجرای بات

```bash
python main.py
```

### ۴. استفاده در تلگرام

در تلگرام به بات خود بروید و `/start` بزنید.

## 📱 دستورات بات

| دستور | توضیح |
|--------|--------|
| `/start` | شروع و نمایش منوی اصلی |
| `/scan` | اسکن فوری تمام نمادها |
| `/status` | نمایش وضعیت بات |
| `/cancel` | لغو عملیات فعلی |

## ⚙️ منوی تنظیمات

- **📈 انتخاب نمادها** — فعال/غیرفعال کردن نمادها
- **⏰ انتخاب تایم‌فریم‌ها** — فعال/غیرفعال کردن تایم‌فریم‌ها
- **➕ افزودن نماد دلخواه** — اضافه کردن نماد جدید (مثلاً EURCHF)
- **➖ حذف نماد دلخواه** — حذف نمادهای اضافه شده
- **▶️ شروع اسکن خودکار** — اسکن دوره‌ای خودکار
- **⏹ توقف اسکن خودکار** — متوقف کردن اسکن

## 🔍 نحوه دریافت Chat ID

۱. به بات [@userinfobot](https://t.me/userinfobot) بروید
۲. دستور `/start` بزنید
۳. عدد `Id` همان Chat ID شماست

## 📊 انواع واگرایی

| نوع | قیمت | RSI | سیگنال |
|------|-------|-----|--------|
| صعودی معمولی | Lower Low | Higher Low | بازگشت صعودی |
| نزولی معمولی | Higher High | Lower High | بازگشت نزولی |
| صعودی مخفی | Higher Low | Lower Low | ادامه صعود |
| نزولی مخفی | Lower High | Higher High | ادامه نزول |

## 🐧 دیپلوی روی سرور لینوکسی (۲۴/۷)

> **توجه:** MT5 روی لینوکس نصب نمی‌شه. این بات از **yfinance** استفاده می‌کنه که روی لینوکس بدون مشکل کار می‌کنه.

### روش ۱: Docker (پیشنهادی) 🐳

```bash
# کلون کردن پروژه
git clone <your-repo-url>
cd "trade observetory bot"

# تنظیم .env
nano .env

# اجرا با Docker Compose (ری‌استارت خودکار)
docker compose up -d

# مشاهده لاگ‌ها
docker compose logs -f

# توقف
docker compose down
```

### روش ۲: systemd سرویس

```bash
# نصب وابستگی‌ها
python3 -m venv venv
./venv/bin/pip install -r requirements.txt

# ساخت سرویس
sudo nano /etc/systemd/system/forex-bot.service
```

محتوای فایل سرویس:
```ini
[Unit]
Description=Forex RSI Divergence Bot
After=network.target

[Service]
Type=simple
User=your_username
WorkingDirectory=/path/to/trade-observetory-bot
ExecStart=/path/to/trade-observetory-bot/venv/bin/python main.py
Restart=always
RestartSec=10

[Install]
WantedBy=multi-user.target
```

```bash
# فعال‌سازی و شروع
sudo systemctl enable forex-bot
sudo systemctl start forex-bot

# مشاهده وضعیت
sudo systemctl status forex-bot

# مشاهده لاگ‌ها
journalctl -u forex-bot -f
```

