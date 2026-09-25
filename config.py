"""
تنظیمات اصلی بات واگرایی RSI فارکس
"""
import os
from dotenv import load_dotenv

load_dotenv()

# ───────────────────────── Telegram ─────────────────────────
TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN", "")
TELEGRAM_CHAT_ID = os.getenv("TELEGRAM_CHAT_ID", "")

# ───────────────────────── MetaTrader 5 ─────────────────────
MT5_LOGIN = os.getenv("MT5_LOGIN", "")
MT5_PASSWORD = os.getenv("MT5_PASSWORD", "")
MT5_SERVER = os.getenv("MT5_SERVER", "")

# ───────────────────────── Data Source ──────────────────────
DATA_SOURCE = os.getenv("DATA_SOURCE", "yfinance")  # "mt5" or "yfinance"

# ───────────────────────── Forex Symbols ────────────────────
# نمادهای قابل انتخاب فارکس
AVAILABLE_SYMBOLS = [
    "NZDJPY", "EURUSD", "GBPCHF", "AUDCAD",
    "EURGBP", "XAUUSD", "COPPER",
    "GBPUSD", "USDJPY", "USDCHF",
    "AUDUSD", "NZDUSD", "USDCAD",
    "EURJPY", "GBPJPY", "AUDJPY",
]

# نمادهای پیش‌فرض فعال
DEFAULT_SYMBOLS = ["NZDJPY", "EURUSD", "GBPCHF", "AUDCAD", "EURGBP", "XAUUSD", "COPPER"]

# ───────────────────────── Timeframes ───────────────────────
# مپینگ تایم‌فریم‌ها
AVAILABLE_TIMEFRAMES = {
    "M1":  {"label": "۱ دقیقه",   "minutes": 1},
    "M2":  {"label": "۲ دقیقه",   "minutes": 2},
    "M5":  {"label": "۵ دقیقه",   "minutes": 5},
    "M15": {"label": "۱۵ دقیقه",  "minutes": 15},
    "M30": {"label": "۳۰ دقیقه",  "minutes": 30},
    "H1":  {"label": "۱ ساعته",   "minutes": 60},
    "H4":  {"label": "۴ ساعته",   "minutes": 240},
    "D1":  {"label": "روزانه",    "minutes": 1440},
}

DEFAULT_TIMEFRAMES = ["M1", "M2", "M5", "M15", "H1"]

# ───────────────────────── Divergence Type Filter ───────────
# انواع واگرایی قابل انتخاب
# regular = معمولی (Regular)  |  hidden = مخفی (Hidden)
AVAILABLE_DIVERGENCE_TYPES = {
    "regular": {"label": "واگرایی معمولی (Regular)", "emoji": "📊"},
    "hidden":  {"label": "واگرایی مخفی (Hidden)",  "emoji": "🔮"},
}

# پیش‌فرض: هر دو نوع واگرایی فعال باشند
DEFAULT_DIVERGENCE_TYPES = ["regular", "hidden"]

# ───────────────────────── RSI Settings ─────────────────────
RSI_PERIOD = 14                # دوره RSI
RSI_OVERBOUGHT = 70            # سطح اشباع خرید
RSI_OVERSOLD = 30              # سطح اشباع فروش

# ───────────────────────── Analysis ─────────────────────────
CANDLE_COUNT = 120             # تعداد کندل برای آنالیز
PIVOT_ORDER = 5                # حساسیت پیدا کردن قله/دره (عدد بزرگتر = حساسیت کمتر)
MAX_PIVOT_LOOKBACK = 3         # حداکثر تعداد پیوت‌های اخیر برای بررسی واگرایی

# ───────────────────────── Scanner ──────────────────────────
SCAN_INTERVAL_SECONDS = 60     # فاصله زمانی اسکن (ثانیه)
SIGNAL_COOLDOWN_MINUTES = 60   # حداقل فاصله بین ارسال سیگنال تکراری (دقیقه)
MIN_DIVERGENCE_CONFIDENCE = 65 # حداقل درصد اعتبار واگرایی برای نمایش (65٪ = فقط سیگنال‌های قوی و بسیار قوی)

# ───────────────────────── yfinance Symbol Mapping ──────────
# مپینگ نمادها از فرمت فارکس به فرمت yfinance
YFINANCE_SYMBOL_MAP = {
    "NZDJPY": "NZDJPY=X",
    "EURUSD": "EURUSD=X",
    "GBPCHF": "GBPCHF=X",
    "AUDCAD": "AUDCAD=X",
    "EURGBP": "EURGBP=X",
    "GBPUSD": "GBPUSD=X",
    "USDJPY": "USDJPY=X",
    "USDCHF": "USDCHF=X",
    "AUDUSD": "AUDUSD=X",
    "NZDUSD": "NZDUSD=X",
    "USDCAD": "USDCAD=X",
    "EURJPY": "EURJPY=X",
    "GBPJPY": "GBPJPY=X",
    "AUDJPY": "AUDJPY=X",
    "XAUUSD": "GC=F",      # Gold futures (XAUUSD=X doesn't exist on Yahoo)
    "XAGUSD": "SI=F",      # Silver futures
    "COPPER": "HG=F",      # Copper futures
    "XCUUSD": "HG=F",      # Copper futures
    "USOUSD": "CL=F",   # Crude Oil futures
    "WTI":    "CL=F",   # Crude Oil futures
    "BRENT":  "BZ=F",   # Brent Crude futures
    "BTCUSD": "BTC-USD",# Bitcoin
    "ETHUSD": "ETH-USD",# Ethereum
}

# مپینگ تایم‌فریم به interval در yfinance
YFINANCE_INTERVAL_MAP = {
    "M1":  "1m",
    "M2":  "2m",
    "M5":  "5m",
    "M15": "15m",
    "M30": "30m",
    "H1":  "1h",
    "H4":  "4h",   # Note: yfinance may not support 4h directly
    "D1":  "1d",
}

# مپینگ تایم‌فریم به period در yfinance (چقدر تاریخچه)
YFINANCE_PERIOD_MAP = {
    "M1":  "5d",
    "M2":  "5d",
    "M5":  "5d",
    "M15": "10d",
    "M30": "30d",
    "H1":  "30d",
    "H4":  "60d",
    "D1":  "180d",
}
