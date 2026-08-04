"""
محاسبه اندیکاتور RSI
"""
import pandas as pd
import numpy as np
import logging

logger = logging.getLogger(__name__)


def calculate_rsi(df: pd.DataFrame, period: int = 14, column: str = "close") -> pd.DataFrame:
    """
    محاسبه RSI و اضافه کردن ستون 'rsi' به DataFrame

    Args:
        df: DataFrame شامل ستون close
        period: دوره RSI (پیش‌فرض ۱۴)
        column: نام ستون قیمت

    Returns:
        DataFrame با ستون rsi اضافه شده
    """
    df = df.copy()

    # محاسبه تغییرات قیمت
    delta = df[column].diff()

    # جداسازی سود و ضرر
    gain = delta.where(delta > 0, 0.0)
    loss = (-delta).where(delta < 0, 0.0)

    # میانگین متحرک نمایی (EMA) — روش Wilder
    avg_gain = gain.ewm(alpha=1 / period, min_periods=period, adjust=False).mean()
    avg_loss = loss.ewm(alpha=1 / period, min_periods=period, adjust=False).mean()

    # محاسبه RS و RSI
    rs = avg_gain / avg_loss
    rsi = 100 - (100 / (1 + rs))

    # مدیریت حالت‌های خاص
    rsi = rsi.replace([np.inf, -np.inf], np.nan)

    df["rsi"] = rsi

    logger.debug(f"RSI({period}) محاسبه شد. آخرین مقدار: {rsi.iloc[-1]:.2f}")
    return df
