"""
🤖 بات تشخیص واگرایی RSI فارکس
نقطه شروع برنامه
"""
import logging
import sys

from dotenv import load_dotenv
from telegram.ext import ApplicationBuilder

from config import TELEGRAM_BOT_TOKEN, DATA_SOURCE
from bot.handlers import get_handlers
from scheduler.scanner import DivergenceScanner

# ═════════════════════════════════════════════════════════════
#  Logging Setup
# ═════════════════════════════════════════════════════════════

import os

# مسیر فایل لاگ — سازگار با Docker
LOG_DIR = os.environ.get("LOG_DIR", ".")
os.makedirs(LOG_DIR, exist_ok=True)
LOG_FILE = os.path.join(LOG_DIR, "bot.log")

log_handlers = [logging.StreamHandler(sys.stdout)]
try:
    log_handlers.append(logging.FileHandler(LOG_FILE, encoding="utf-8"))
except (OSError, PermissionError):
    pass  # در Docker ممکنه دسترسی نباشه — فقط stdout

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s │ %(levelname)-7s │ %(name)-25s │ %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
    handlers=log_handlers,
)

# کاهش لاگ‌های اضافی
logging.getLogger("httpx").setLevel(logging.WARNING)
logging.getLogger("telegram").setLevel(logging.WARNING)
logging.getLogger("apscheduler").setLevel(logging.WARNING)

logger = logging.getLogger(__name__)


# ═════════════════════════════════════════════════════════════
#  Initialize MT5 (if configured)
# ═════════════════════════════════════════════════════════════

def init_data_source():
    """راه‌اندازی منبع داده"""
    if DATA_SOURCE == "mt5":
        from data.mt5_fetcher import initialize_mt5
        if not initialize_mt5():
            logger.error("❌ خطا در اتصال به MetaTrader 5!")
            logger.info("💡 می‌توانید DATA_SOURCE=yfinance در .env تنظیم کنید.")
            sys.exit(1)
        logger.info("✅ اتصال به MetaTrader 5 برقرار شد.")
    else:
        logger.info("📊 منبع داده: yfinance")
        try:
            import yfinance  # noqa: F401
            logger.info("✅ yfinance نصب شده و آماده است.")
        except ImportError:
            logger.error("❌ yfinance نصب نیست! با دستور زیر نصب کنید:")
            logger.error("   pip install yfinance")
            sys.exit(1)


# ═════════════════════════════════════════════════════════════
#  Main
# ═════════════════════════════════════════════════════════════

import asyncio
from telegram.request import HTTPXRequest
from telegram.error import TimedOut, NetworkError


async def global_error_handler(update, context):
    """مدیریت خطاهای غیرمنتظره و تایم‌اوت‌های شبکه"""
    err = context.error
    if isinstance(err, (TimedOut, NetworkError)):
        logger.warning(f"⚠️ خطای شبکه یا تایم‌اوت تلگرام: {err}")
    else:
        logger.error(f"❌ خطای غیرمنتظره: {err}", exc_info=context.error)


def main():
    """راه‌اندازی و اجرای بات"""
    load_dotenv()

    # بررسی توکن
    if not TELEGRAM_BOT_TOKEN or TELEGRAM_BOT_TOKEN == "YOUR_BOT_TOKEN_HERE":
        logger.error("❌ TELEGRAM_BOT_TOKEN تنظیم نشده!")
        logger.info("💡 توکن بات رو از @BotFather بگیرید و در فایل .env قرار بدید.")
        sys.exit(1)

    # راه‌اندازی منبع داده
    init_data_source()

    # ساخت اسکنر
    scanner = DivergenceScanner()

    # تنظیم درخواست‌های HTTPX با تایم‌اوت مناسب (۳۰ ثانیه)
    request_config = HTTPXRequest(
        connect_timeout=30.0,
        read_timeout=30.0,
        write_timeout=30.0,
        pool_timeout=30.0,
    )

    # ساخت بات تلگرام
    logger.info("🤖 در حال راه‌اندازی بات تلگرام...")
    app = (
        ApplicationBuilder()
        .token(TELEGRAM_BOT_TOKEN)
        .request(request_config)
        .build()
    )

    # ذخیره اسکنر در bot_data برای دسترسی از هندلرها
    app.bot_data["scanner"] = scanner

    # ثبت هندلرها
    for handler in get_handlers():
        app.add_handler(handler)

    # ثبت هندلر خطا
    app.add_error_handler(global_error_handler)

    # شروع بات
    logger.info("✅ بات آماده است! در تلگرام /start بزنید.")
    logger.info("━" * 50)

    app.run_polling(drop_pending_updates=True)

    # خاموش شدن تمیز
    if DATA_SOURCE == "mt5":
        from data.mt5_fetcher import shutdown_mt5
        shutdown_mt5()

    logger.info("👋 بات خاموش شد.")


if __name__ == "__main__":
    main()
