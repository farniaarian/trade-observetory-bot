"""
تشخیص واگرایی بین نمودار قیمت و RSI

انواع واگرایی:
──────────────────────────────────────────────────────
واگرایی معمولی صعودی (Regular Bullish):
    قیمت: Lower Low  ←  RSI: Higher Low
    → سیگنال بازگشت صعودی

واگرایی معمولی نزولی (Regular Bearish):
    قیمت: Higher High  ←  RSI: Lower High
    → سیگنال بازگشت نزولی

واگرایی مخفی صعودی (Hidden Bullish):
    قیمت: Higher Low  ←  RSI: Lower Low
    → سیگنال ادامه روند صعودی

واگرایی مخفی نزولی (Hidden Bearish):
    قیمت: Lower High  ←  RSI: Higher High
    → سیگنال ادامه روند نزولی
──────────────────────────────────────────────────────
"""
import logging
from dataclasses import dataclass
from enum import Enum

import numpy as np
import pandas as pd
from scipy.signal import argrelextrema

from config import PIVOT_ORDER, MAX_PIVOT_LOOKBACK, RSI_OVERBOUGHT, RSI_OVERSOLD, CANDLE_COUNT

logger = logging.getLogger(__name__)


# ═════════════════════════════════════════════════════════════
#  Data Models
# ═════════════════════════════════════════════════════════════

class DivergenceType(Enum):
    REGULAR_BULLISH = "واگرایی صعودی معمولی (Regular Bullish)"
    REGULAR_BEARISH = "واگرایی نزولی معمولی (Regular Bearish)"
    HIDDEN_BULLISH = "واگرایی صعودی مخفی (Hidden Bullish)"
    HIDDEN_BEARISH = "واگرایی نزولی مخفی (Hidden Bearish)"


@dataclass
class PivotPoint:
    """نقطه پیوت (قله یا دره)"""
    index: int        # ایندکس در DataFrame
    price: float      # مقدار قیمت (close)
    rsi: float        # مقدار RSI


@dataclass
class Divergence:
    """واگرایی شناسایی شده"""
    type: DivergenceType
    point_a: PivotPoint    # نقطه قبلی (قدیمی‌تر)
    point_b: PivotPoint    # نقطه فعلی (جدیدتر)
    symbol: str = ""
    timeframe: str = ""
    total_candles: int = CANDLE_COUNT  # تعداد کل کندل‌ها (برای محاسبه تازگی)

    @property
    def emoji(self) -> str:
        if self.type in (DivergenceType.REGULAR_BULLISH, DivergenceType.HIDDEN_BULLISH):
            return "🟢"
        return "🔴"

    @property
    def direction(self) -> str:
        if self.type in (DivergenceType.REGULAR_BULLISH, DivergenceType.HIDDEN_BULLISH):
            return "صعودی"
        return "نزولی"

    @property
    def confidence(self) -> float:
        """
        امتیاز اعتبار واگرایی (0-100%)

        بر اساس ۴ فاکتور:
        1. نزدیکی RSI به سطوح اشباع (30%)
        2. بزرگی اختلاف RSI بین دو نقطه (25%)
        3. بزرگی اختلاف قیمت بین دو نقطه (20%)
        4. تازگی نقطه B (25%)
        """
        score = 0.0

        rsi_a = self.point_a.rsi
        rsi_b = self.point_b.rsi

        # ── ۱. نزدیکی RSI به اشباع / سطح مطلوب (0-30 امتیاز) ──
        if self.type == DivergenceType.REGULAR_BULLISH:
            # واگرایی صعودی معمولی: RSI هرچه پایین‌تر (نزدیک‌تر به اشباع فروش 30) = قوی‌تر
            rsi_extremity = max(0, RSI_OVERSOLD + 15 - min(rsi_a, rsi_b)) / (RSI_OVERSOLD + 15)
        elif self.type == DivergenceType.REGULAR_BEARISH:
            # واگرایی نزولی معمولی: RSI هرچه بالاتر (نزدیک‌تر به اشباع خرید 70) = قوی‌تر
            rsi_extremity = max(0, max(rsi_a, rsi_b) - (RSI_OVERBOUGHT - 15)) / (100 - RSI_OVERBOUGHT + 15)
        elif self.type == DivergenceType.HIDDEN_BULLISH:
            # واگرایی صعودی مخفی: در روند صعودی RSI معمولاً بین 35 تا 55 قرار دارد
            rsi_extremity = max(0, 1.0 - abs(min(rsi_a, rsi_b) - 45) / 25)
        else:  # HIDDEN_BEARISH
            # واگرایی نزولی مخفی: در روند نزولی RSI معمولاً بین 45 تا 65 قرار دارد
            rsi_extremity = max(0, 1.0 - abs(max(rsi_a, rsi_b) - 55) / 25)
        score += min(rsi_extremity, 1.0) * 30

        # ── ۲. بزرگی اختلاف RSI (0-25 امتیاز) ──
        rsi_diff = abs(rsi_b - rsi_a)
        # اختلاف RSI بین ۳ تا ۲۰ رو به ۰-۱ مپ می‌کنیم
        rsi_magnitude = min(max(rsi_diff - 3, 0) / 17, 1.0)
        score += rsi_magnitude * 25

        # ── ۳. بزرگی اختلاف قیمت نسبی (0-20 امتیاز) ──
        price_a = self.point_a.price
        price_b = self.point_b.price
        if price_a > 0:
            price_diff_pct = abs(price_b - price_a) / price_a * 100
            # اختلاف قیمت ۰.۰۵٪ تا ۱٪ رو به ۰-۱ مپ می‌کنیم
            price_magnitude = min(max(price_diff_pct - 0.05, 0) / 0.95, 1.0)
        else:
            price_magnitude = 0
        score += price_magnitude * 20

        # ── ۴. تازگی نقطه B (0-25 امتیاز) ──
        # هرچه نقطه B به آخرین کندل نزدیک‌تر = تازه‌تر = بهتر
        candles_from_end = self.total_candles - self.point_b.index
        # اگر ۱ تا ۱۰ کندل از آخر فاصله داره = خیلی تازه
        if candles_from_end <= 10:
            recency = 1.0
        elif candles_from_end <= 30:
            recency = 1.0 - (candles_from_end - 10) / 20 * 0.5  # ۰.۵ تا ۱
        else:
            recency = max(0, 0.5 - (candles_from_end - 30) / 40)  # ۰ تا ۰.۵
        score += recency * 25

        return round(min(score, 100), 1)

    @property
    def confidence_label(self) -> str:
        """برچسب اعتبار"""
        c = self.confidence
        if c >= 80:
            return "🔥 بسیار قوی"
        elif c >= 65:
            return "💪 قوی"
        elif c >= 50:
            return "✅ متوسط"
        elif c >= 35:
            return "⚠️ ضعیف"
        else:
            return "❌ بسیار ضعیف"


# ═════════════════════════════════════════════════════════════
#  Pivot Detection
# ═════════════════════════════════════════════════════════════

def find_peaks(series: np.ndarray, order: int = PIVOT_ORDER) -> np.ndarray:
    """پیدا کردن قله‌ها (local maxima)"""
    peaks = argrelextrema(series, np.greater_equal, order=order)[0]
    return peaks


def find_troughs(series: np.ndarray, order: int = PIVOT_ORDER) -> np.ndarray:
    """پیدا کردن دره‌ها (local minima)"""
    troughs = argrelextrema(series, np.less_equal, order=order)[0]
    return troughs


# ═════════════════════════════════════════════════════════════
#  Divergence Detection Functions
# ═════════════════════════════════════════════════════════════

def detect_regular_bullish(
    price_low: np.ndarray, rsi: np.ndarray, troughs: np.ndarray,
    max_lookback: int = MAX_PIVOT_LOOKBACK,
) -> list[Divergence]:
    """
    واگرایی صعودی معمولی:
    قیمت Lower Low می‌زند اما RSI Higher Low می‌زند
    """
    divergences = []
    if len(troughs) < 2:
        return divergences

    recent = troughs[-max_lookback:]

    for i in range(len(recent)):
        for j in range(i + 1, len(recent)):
            idx_a = recent[i]  # نقطه قبلی
            idx_b = recent[j]  # نقطه فعلی

            price_a, price_b = price_low[idx_a], price_low[idx_b]
            rsi_a, rsi_b = rsi[idx_a], rsi[idx_b]

            # قیمت: Lower Low  و  RSI: Higher Low
            if price_b < price_a and rsi_b > rsi_a:
                # ─── بررسی نفوذهای میانی ───
                segment_price = price_low[idx_a:idx_b + 1]
                if np.min(segment_price) < price_b * 0.999:  # نبايد کف نفوذی شدیدتری زده باشد
                    continue

                segment_rsi = rsi[idx_a:idx_b + 1]
                if np.min(segment_rsi) < rsi_a - 4.0:  # RSI نبايد خیلی پایین‌تر از rsi_a رفته باشد
                    continue

                divergences.append(Divergence(
                    type=DivergenceType.REGULAR_BULLISH,
                    point_a=PivotPoint(idx_a, price_a, rsi_a),
                    point_b=PivotPoint(idx_b, price_b, rsi_b),
                ))

    return divergences


def detect_regular_bearish(
    price_high: np.ndarray, rsi: np.ndarray, peaks: np.ndarray,
    max_lookback: int = MAX_PIVOT_LOOKBACK,
) -> list[Divergence]:
    """
    واگرایی نزولی معمولی:
    قیمت Higher High می‌زند اما RSI Lower High می‌زند
    """
    divergences = []
    if len(peaks) < 2:
        return divergences

    recent = peaks[-max_lookback:]

    for i in range(len(recent)):
        for j in range(i + 1, len(recent)):
            idx_a = recent[i]
            idx_b = recent[j]

            price_a, price_b = price_high[idx_a], price_high[idx_b]
            rsi_a, rsi_b = rsi[idx_a], rsi[idx_b]

            # قیمت: Higher High  و  RSI: Lower High
            if price_b > price_a and rsi_b < rsi_a:
                # ─── بررسی نفوذهای میانی ───
                segment_price = price_high[idx_a:idx_b + 1]
                if np.max(segment_price) > price_b * 1.001:
                    continue

                segment_rsi = rsi[idx_a:idx_b + 1]
                if np.max(segment_rsi) > rsi_a + 4.0:
                    continue

                divergences.append(Divergence(
                    type=DivergenceType.REGULAR_BEARISH,
                    point_a=PivotPoint(idx_a, price_a, rsi_a),
                    point_b=PivotPoint(idx_b, price_b, rsi_b),
                ))

    return divergences


def detect_hidden_bullish(
    price_low: np.ndarray, rsi: np.ndarray, troughs: np.ndarray,
    max_lookback: int = MAX_PIVOT_LOOKBACK,
) -> list[Divergence]:
    """
    واگرایی صعودی مخفی:
    قیمت Higher Low می‌زند اما RSI Lower Low می‌زند
    """
    divergences = []
    if len(troughs) < 2:
        return divergences

    recent = troughs[-max_lookback:]

    for i in range(len(recent)):
        for j in range(i + 1, len(recent)):
            idx_a = recent[i]
            idx_b = recent[j]

            price_a, price_b = price_low[idx_a], price_low[idx_b]
            rsi_a, rsi_b = rsi[idx_a], rsi[idx_b]

            # قیمت: Higher Low  و  RSI: Lower Low
            if price_b > price_a and rsi_b < rsi_a:
                # ─── بررسی نفوذهای میانی ───
                segment_price = price_low[idx_a:idx_b + 1]
                if np.min(segment_price) < price_a * 0.999:
                    continue

                divergences.append(Divergence(
                    type=DivergenceType.HIDDEN_BULLISH,
                    point_a=PivotPoint(idx_a, price_a, rsi_a),
                    point_b=PivotPoint(idx_b, price_b, rsi_b),
                ))

    return divergences


def detect_hidden_bearish(
    price_high: np.ndarray, rsi: np.ndarray, peaks: np.ndarray,
    max_lookback: int = MAX_PIVOT_LOOKBACK,
) -> list[Divergence]:
    """
    واگرایی نزولی مخفی:
    قیمت Lower High می‌زند اما RSI Higher High می‌زند
    """
    divergences = []
    if len(peaks) < 2:
        return divergences

    recent = peaks[-max_lookback:]

    for i in range(len(recent)):
        for j in range(i + 1, len(recent)):
            idx_a = recent[i]
            idx_b = recent[j]

            price_a, price_b = price_high[idx_a], price_high[idx_b]
            rsi_a, rsi_b = rsi[idx_a], rsi[idx_b]

            # قیمت: Lower High  و  RSI: Higher High
            if price_b < price_a and rsi_b > rsi_a:
                # ─── بررسی نفوذهای میانی ───
                segment_price = price_high[idx_a:idx_b + 1]
                if np.max(segment_price) > price_a * 1.001:
                    continue

                divergences.append(Divergence(
                    type=DivergenceType.HIDDEN_BEARISH,
                    point_a=PivotPoint(idx_a, price_a, rsi_a),
                    point_b=PivotPoint(idx_b, price_b, rsi_b),
                ))

    return divergences


# ═════════════════════════════════════════════════════════════
#  Main Scanner
# ═════════════════════════════════════════════════════════════

def scan_all_divergences(
    df: pd.DataFrame,
    symbol: str = "",
    timeframe: str = "",
    pivot_order: int = PIVOT_ORDER,
) -> list[Divergence]:
    """
    بررسی تمام انواع واگرایی در یک DataFrame

    Args:
        df: DataFrame شامل ستون‌های 'close' و 'rsi' (و اختیاری 'high', 'low')
        symbol: نماد (برای اطلاعات سیگنال)
        timeframe: تایم‌فریم (برای اطلاعات سیگنال)
        pivot_order: حساسیت پیوت

    Returns:
        لیست واگرایی‌های یافت شده
    """
    if "close" not in df.columns or "rsi" not in df.columns:
        logger.error("DataFrame باید ستون‌های 'close' و 'rsi' داشته باشد.")
        return []

    valid = df.dropna(subset=["close", "rsi"]).copy()
    if len(valid) < pivot_order * 2 + 1:
        logger.warning(f"داده کافی نیست ({len(valid)} کندل). حداقل {pivot_order * 2 + 1} لازم است.")
        return []

    has_high_low = "high" in valid.columns and "low" in valid.columns
    price_close = valid["close"].values
    price_high = valid["high"].values if has_high_low else price_close
    price_low = valid["low"].values if has_high_low else price_close
    rsi = valid["rsi"].values

    # پیدا کردن پیوت‌ها (قله از روی High و دره از روی Low)
    peaks = find_peaks(price_high, order=pivot_order)
    troughs = find_troughs(price_low, order=pivot_order)

    logger.debug(f"{symbol} {timeframe}: {len(peaks)} قله، {len(troughs)} دره یافت شد.")

    # بررسی همه انواع واگرایی
    all_divergences: list[Divergence] = []

    all_divergences.extend(detect_regular_bullish(price_low, rsi, troughs))
    all_divergences.extend(detect_regular_bearish(price_high, rsi, peaks))
    all_divergences.extend(detect_hidden_bullish(price_low, rsi, troughs))
    all_divergences.extend(detect_hidden_bearish(price_high, rsi, peaks))

    # تنظیم اطلاعات نماد و تایم‌فریم و تعداد کندل
    total = len(valid)
    for div in all_divergences:
        div.symbol = symbol
        div.timeframe = timeframe
        div.total_candles = total

    if all_divergences:
        logger.info(
            f"🔔 {len(all_divergences)} واگرایی برای {symbol} ({timeframe}) یافت شد: "
            + ", ".join(f"{d.type.value} ({d.confidence}%)" for d in all_divergences)
        )
    else:
        logger.debug(f"بدون واگرایی برای {symbol} ({timeframe})")

    return all_divergences

