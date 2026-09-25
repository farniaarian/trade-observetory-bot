"""
دریافت داده‌های OHLC فارکس
پشتیبانی از دو منبع: MetaTrader 5 (ویندوز) و yfinance (همه پلتفرم‌ها)
"""
import logging
import pandas as pd
from config import (
    DATA_SOURCE, MT5_LOGIN, MT5_PASSWORD, MT5_SERVER,
    CANDLE_COUNT, YFINANCE_SYMBOL_MAP,
    YFINANCE_INTERVAL_MAP, YFINANCE_PERIOD_MAP,
)

logger = logging.getLogger(__name__)


# ═════════════════════════════════════════════════════════════
#  yfinance Data Fetcher (macOS / Linux / Windows)
# ═════════════════════════════════════════════════════════════

def _fetch_yfinance(symbol: str, timeframe: str, count: int) -> pd.DataFrame | None:
    """دریافت داده از yfinance"""
    try:
        import yfinance as yf
    except ImportError:
        logger.error("yfinance نصب نیست. با pip install yfinance نصب کنید.")
        return None

    yf_symbol = YFINANCE_SYMBOL_MAP.get(symbol)
    if not yf_symbol:
        logger.warning(f"نماد {symbol} در مپینگ yfinance وجود ندارد.")
        return None

    interval = YFINANCE_INTERVAL_MAP.get(timeframe)
    period = YFINANCE_PERIOD_MAP.get(timeframe)
    if not interval or not period:
        logger.warning(f"تایم‌فریم {timeframe} پشتیبانی نمی‌شود.")
        return None

    # لیست تیکرهای جایگزین برای کامودیتی‌ها (اگر تیکر اصلی جواب نداد)
    _FALLBACK_TICKERS = {
        "XAUUSD": ["XAUUSD=X", "GC=F", "GLD"],
        "XAGUSD": ["XAGUSD=X", "SI=F", "SLV"],
        "COPPER": ["HG=F", "CPER", "COPX"],
    }

    tickers_to_try = [yf_symbol]
    if symbol in _FALLBACK_TICKERS:
        for fb in _FALLBACK_TICKERS[symbol]:
            if fb != yf_symbol and fb not in tickers_to_try:
                tickers_to_try.append(fb)

    for ticker_sym in tickers_to_try:
        try:
            ticker = yf.Ticker(ticker_sym)
            df = ticker.history(period=period, interval=interval)

            if df is None or df.empty:
                logger.debug(f"تیکر {ticker_sym} برای {symbol} ({timeframe}) داده نداشت، تلاش بعدی...")
                continue

            # یکسان‌سازی نام ستون‌ها
            df = df.rename(columns={
                "Open": "open",
                "High": "high",
                "Low": "low",
                "Close": "close",
                "Volume": "volume",
            })

            # فقط ستون‌های لازم
            df = df[["open", "high", "low", "close", "volume"]].copy()
            df.index.name = "time"
            df = df.reset_index()

            # فقط آخرین count کندل
            if len(df) > count:
                df = df.tail(count).reset_index(drop=True)

            if ticker_sym != yf_symbol:
                logger.info(f"⚠️ تیکر اصلی {yf_symbol} جواب نداد، از {ticker_sym} استفاده شد.")

            logger.info(f"✅ {len(df)} کندل {timeframe} برای {symbol} از yfinance دریافت شد.")
            return df

        except Exception as e:
            logger.warning(f"خطا در تیکر {ticker_sym} برای {symbol}: {e}")
            continue

    logger.error(f"❌ هیچ تیکری برای {symbol} ({timeframe}) داده نداشت.")
    return None


# ═════════════════════════════════════════════════════════════
#  MetaTrader 5 Data Fetcher (Windows only)
# ═════════════════════════════════════════════════════════════

# مپینگ تایم‌فریم‌ها به MT5
_MT5_TIMEFRAME_MAP = {}

def _init_mt5_timeframe_map():
    """بارگذاری مپینگ تایم‌فریم‌های MT5 — فقط وقتی MT5 نصب باشد"""
    global _MT5_TIMEFRAME_MAP
    try:
        import MetaTrader5 as mt5
        _MT5_TIMEFRAME_MAP = {
            "M1":  mt5.TIMEFRAME_M1,
            "M2":  mt5.TIMEFRAME_M2,
            "M5":  mt5.TIMEFRAME_M5,
            "M15": mt5.TIMEFRAME_M15,
            "M30": mt5.TIMEFRAME_M30,
            "H1":  mt5.TIMEFRAME_H1,
            "H4":  mt5.TIMEFRAME_H4,
            "D1":  mt5.TIMEFRAME_D1,
        }
    except ImportError:
        pass


def initialize_mt5() -> bool:
    """اتصال و لاگین به MetaTrader 5"""
    try:
        import MetaTrader5 as mt5
    except ImportError:
        logger.error("MetaTrader5 نصب نیست. فقط روی ویندوز قابل نصب است.")
        return False

    if not mt5.initialize():
        logger.error(f"خطا در initialize کردن MT5: {mt5.last_error()}")
        return False

    # لاگین اختیاری
    if MT5_LOGIN and MT5_PASSWORD and MT5_SERVER:
        authorized = mt5.login(
            login=int(MT5_LOGIN),
            password=MT5_PASSWORD,
            server=MT5_SERVER,
        )
        if not authorized:
            logger.error(f"خطا در لاگین MT5: {mt5.last_error()}")
            mt5.shutdown()
            return False

    _init_mt5_timeframe_map()
    logger.info("✅ اتصال به MT5 برقرار شد.")
    return True


def shutdown_mt5():
    """قطع اتصال از MT5"""
    try:
        import MetaTrader5 as mt5
        mt5.shutdown()
        logger.info("MT5 قطع شد.")
    except ImportError:
        pass


def _fetch_mt5(symbol: str, timeframe: str, count: int) -> pd.DataFrame | None:
    """دریافت داده OHLC از MetaTrader 5"""
    try:
        import MetaTrader5 as mt5
    except ImportError:
        logger.error("MetaTrader5 نصب نیست.")
        return None

    mt5_tf = _MT5_TIMEFRAME_MAP.get(timeframe)
    if mt5_tf is None:
        logger.warning(f"تایم‌فریم {timeframe} در MT5 پشتیبانی نمی‌شود.")
        return None

    rates = mt5.copy_rates_from_pos(symbol, mt5_tf, 0, count)
    if rates is None or len(rates) == 0:
        logger.warning(f"داده‌ای برای {symbol} ({timeframe}) از MT5 دریافت نشد: {mt5.last_error()}")
        return None

    df = pd.DataFrame(rates)
    df["time"] = pd.to_datetime(df["time"], unit="s")
    df = df[["time", "open", "high", "low", "close", "tick_volume"]].copy()
    df = df.rename(columns={"tick_volume": "volume"})

    logger.info(f"✅ {len(df)} کندل {timeframe} برای {symbol} از MT5 دریافت شد.")
    return df


# ═════════════════════════════════════════════════════════════
#  Public API
# ═════════════════════════════════════════════════════════════

def fetch_ohlc(symbol: str, timeframe: str, count: int = CANDLE_COUNT) -> pd.DataFrame | None:
    """
    دریافت داده‌های OHLC بر اساس منبع تنظیم شده.

    Returns:
        DataFrame با ستون‌های: time, open, high, low, close, volume
        یا None در صورت خطا
    """
    if DATA_SOURCE == "mt5":
        return _fetch_mt5(symbol, timeframe, count)
    else:
        return _fetch_yfinance(symbol, timeframe, count)
