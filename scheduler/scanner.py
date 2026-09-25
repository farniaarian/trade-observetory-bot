"""
اسکنر دوره‌ای واگرایی
بررسی خودکار نمادها و تایم‌فریم‌های انتخابی در فواصل زمانی مشخص
"""
import asyncio
import logging
from datetime import datetime, timedelta

from config import (
    RSI_PERIOD, CANDLE_COUNT, SCAN_INTERVAL_SECONDS,
    SIGNAL_COOLDOWN_MINUTES, AVAILABLE_TIMEFRAMES,
    TELEGRAM_CHAT_ID, DEFAULT_DIVERGENCE_TYPES,
    MIN_DIVERGENCE_CONFIDENCE,
)
from data.mt5_fetcher import fetch_ohlc
from analysis.rsi import calculate_rsi
from analysis.divergence import scan_all_divergences, Divergence

logger = logging.getLogger(__name__)


class DivergenceScanner:
    """
    اسکنر واگرایی — بررسی دوره‌ای نمادها و ارسال سیگنال

    Features:
    - اسکن فوری (scan_once)
    - اسکن خودکار با فاصله زمانی (start/stop)
    - جلوگیری از سیگنال تکراری (cooldown)
    - فیلتر نوع واگرایی (regular/hidden)
    - فیلتر سیگنال‌های قدیمی (فقط سیگنال‌های امروز)
    """

    def __init__(self):
        self._running = False
        self._task: asyncio.Task | None = None
        # کش برای جلوگیری از سیگنال تکراری
        # key: (symbol, timeframe, divergence_type) → value: last_sent_datetime
        self._signal_cache: dict[tuple, datetime] = {}

    @property
    def is_running(self) -> bool:
        return self._running

    # ═════════════════════════════════════════════════════════
    #  Single Scan
    # ═════════════════════════════════════════════════════════

    async def scan_once(
        self,
        symbols: list[str],
        timeframes: list[str],
        divergence_types: set[str] | None = None,
    ) -> list[str]:
        """
        یک‌بار اسکن تمام نمادها و تایم‌فریم‌ها

        Args:
            symbols: لیست نمادها
            timeframes: لیست تایم‌فریم‌ها
            divergence_types: مجموعه انواع واگرایی فعال ("regular", "hidden")

        Returns:
            لیست پیام‌های فرمت شده واگرایی‌های یافت شده
        """
        if divergence_types is None:
            divergence_types = set(DEFAULT_DIVERGENCE_TYPES)

        messages = []

        for symbol in symbols:
            for tf in timeframes:
                try:
                    divergences = await self._analyze(symbol, tf)

                    for div in divergences:
                        # ─── فیلتر نوع واگرایی ───
                        if not self._matches_type_filter(div, divergence_types):
                            continue

                        # ─── فیلتر سیگنال‌های قدیمی (فقط امروز) ───
                        if self._is_stale_signal(div, tf):
                            logger.debug(
                                f"سیگنال قدیمی فیلتر شد: {div.symbol} {div.timeframe} "
                                f"{div.type.value} (کندل {div.point_b.index})"
                            )
                            continue

                        # ─── فیلتر اعتبار (حداقل درصد) ───
                        if div.confidence < MIN_DIVERGENCE_CONFIDENCE:
                            logger.debug(
                                f"اعتبار پایین: {div.symbol} {div.timeframe} "
                                f"{div.type.value} ({div.confidence}% < {MIN_DIVERGENCE_CONFIDENCE}%)"
                            )
                            continue

                        # بررسی تکراری نبودن
                        if self._is_duplicate(div):
                            logger.debug(f"سیگنال تکراری: {div.symbol} {div.timeframe} {div.type.value}")
                            continue

                        msg = self._format_signal(div)
                        messages.append(msg)
                        self._mark_sent(div)

                except Exception as e:
                    logger.error(f"خطا در اسکن {symbol} ({tf}): {e}", exc_info=True)

        return messages

    def _matches_type_filter(self, div: Divergence, allowed_types: set[str]) -> bool:
        """بررسی اینکه آیا واگرایی با فیلتر نوع مطابقت دارد"""
        div_name = div.type.name.lower()  # e.g. "regular_bullish", "hidden_bearish"
        if "regular" in div_name and "regular" in allowed_types:
            return True
        if "hidden" in div_name and "hidden" in allowed_types:
            return True
        return False

    def _is_stale_signal(self, div: Divergence, timeframe: str) -> bool:
        """
        بررسی اینکه آیا سیگنال قدیمی است

        فیلتر بر اساس تایم‌فریم (در نظر گرفتن تاخیر ۵ کندلی برای تایید پیوت):
        - M5: نقطه B در ۳۰ کندل اخیر
        - M15: نقطه B در ۲۵ کندل اخیر
        - M30: نقطه B در ۲۰ کندل اخیر
        - H1: نقطه B در ۱۵ کندل اخیر
        - H4: نقطه B در ۱۰ کندل اخیر
        - D1: نقطه B در ۸ کندل اخیر
        """
        freshness_map = {
            "M1":  40,
            "M2":  35,
            "M5":  30,
            "M15": 25,
            "M30": 20,
            "H1":  15,
            "H4":  10,
            "D1":  8,
        }
        max_age = freshness_map.get(timeframe, 20)

        # استفاده از تعداد کل کندل‌های واقعی به جای مقدار ثابت
        total_candles = div.total_candles
        if div.point_b.index < (total_candles - max_age):
            return True

        return False

    async def _analyze(self, symbol: str, timeframe: str) -> list[Divergence]:
        """آنالیز یک نماد در یک تایم‌فریم"""
        # دریافت داده (sync call in async context)
        loop = asyncio.get_event_loop()
        df = await loop.run_in_executor(
            None, fetch_ohlc, symbol, timeframe, CANDLE_COUNT
        )

        if df is None or df.empty:
            return []

        # محاسبه RSI
        df = calculate_rsi(df, period=RSI_PERIOD)

        # تشخیص واگرایی
        divergences = scan_all_divergences(df, symbol=symbol, timeframe=timeframe)

        return divergences

    # ═════════════════════════════════════════════════════════
    #  Auto Scan (Periodic)
    # ═════════════════════════════════════════════════════════

    async def start(self, context):
        """شروع اسکن خودکار"""
        if self._running:
            logger.info("اسکنر قبلاً فعال است.")
            return

        self._running = True
        self._task = asyncio.create_task(self._auto_scan_loop(context))
        logger.info(f"▶️ اسکن خودکار شروع شد (هر {SCAN_INTERVAL_SECONDS} ثانیه)")

    def stop(self):
        """توقف اسکن خودکار"""
        self._running = False
        if self._task and not self._task.done():
            self._task.cancel()
        logger.info("⏹ اسکن خودکار متوقف شد.")

    async def _auto_scan_loop(self, context):
        """حلقه اسکن خودکار"""
        while self._running:
            try:
                # دریافت نمادها، تایم‌فریم‌ها و chat_id از user_data یا config
                user_data = context.user_data if hasattr(context, 'user_data') else {}
                symbols = list(user_data.get("symbols", []))
                timeframes = list(user_data.get("timeframes", []))
                div_types = user_data.get("divergence_types", set(DEFAULT_DIVERGENCE_TYPES))
                chat_id = user_data.get("chat_id") or TELEGRAM_CHAT_ID

                if not chat_id or str(chat_id).startswith("YOUR_"):
                    logger.warning("Chat ID معتبری پیدا نشد. در تلگرام /start بزنید یا TELEGRAM_CHAT_ID را تنظیم کنید.")
                    await asyncio.sleep(SCAN_INTERVAL_SECONDS)
                    continue

                if not symbols or not timeframes:
                    logger.debug("نماد یا تایم‌فریمی انتخاب نشده. منتظر تنظیمات...")
                    await asyncio.sleep(SCAN_INTERVAL_SECONDS)
                    continue

                logger.info(f"🔍 اسکن خودکار: {len(symbols)} نماد × {len(timeframes)} تایم‌فریم")

                messages = await self.scan_once(symbols, timeframes, divergence_types=div_types)

                # ارسال سیگنال‌ها
                for msg in messages:
                    try:
                        await context.bot.send_message(
                            chat_id=int(chat_id),
                            text=msg,
                            parse_mode="Markdown",
                        )
                    except Exception as e:
                        if "Chat not found" in str(e):
                            logger.error(
                                f"خطا در ارسال پیام به chat_id={chat_id}: Chat not found! "
                                "ابتدا در تلگرام به بات دستور /start را ارسال کنید."
                            )
                        else:
                            logger.error(f"خطا در ارسال پیام تلگرام: {e}")
                    
                    await asyncio.sleep(0.3)

                if messages:
                    logger.info(f"📨 {len(messages)} سیگنال ارسال شد.")

            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error(f"خطا در حلقه اسکن خودکار: {e}", exc_info=True)

            await asyncio.sleep(SCAN_INTERVAL_SECONDS)

    # ═════════════════════════════════════════════════════════
    #  Signal Formatting
    # ═════════════════════════════════════════════════════════

    def _format_signal(self, div: Divergence) -> str:
        """فرمت‌دهی پیام سیگنال واگرایی"""
        tf_label = AVAILABLE_TIMEFRAMES.get(div.timeframe, {}).get("label", div.timeframe)

        # تعیین جهت حرکت قیمت و RSI
        if div.type.name.startswith("REGULAR_BULLISH"):
            price_dir = "↓ Lower Low"
            rsi_dir = "↑ Higher Low"
            signal = "🟢 سیگنال بازگشت صعودی"
        elif div.type.name.startswith("REGULAR_BEARISH"):
            price_dir = "↑ Higher High"
            rsi_dir = "↓ Lower High"
            signal = "🔴 سیگنال بازگشت نزولی"
        elif div.type.name.startswith("HIDDEN_BULLISH"):
            price_dir = "↑ Higher Low"
            rsi_dir = "↓ Lower Low"
            signal = "🟢 سیگنال ادامه روند صعودی"
        else:  # HIDDEN_BEARISH
            price_dir = "↓ Lower High"
            rsi_dir = "↑ Higher High"
            signal = "🔴 سیگنال ادامه روند نزولی"

        msg = (
            f"🔔 *واگرایی یافت شد!*\n"
            f"{'━' * 28}\n\n"
            f"📊 *نماد:* `{div.symbol}`\n"
            f"⏰ *تایم‌فریم:* {tf_label} ({div.timeframe})\n"
            f"{div.emoji} *نوع:* {div.type.value}\n"
            f"🎯 *اعتبار:* {div.confidence}% {div.confidence_label}\n\n"
            f"💰 *قیمت:*\n"
            f"  • نقطه ۱: `{div.point_a.price:.5f}` (کندل {div.point_a.index})\n"
            f"  • نقطه ۲: `{div.point_b.price:.5f}` (کندل {div.point_b.index}) {price_dir}\n\n"
            f"📉 *RSI:*\n"
            f"  • نقطه ۱: `{div.point_a.rsi:.1f}` (کندل {div.point_a.index})\n"
            f"  • نقطه ۲: `{div.point_b.rsi:.1f}` (کندل {div.point_b.index}) {rsi_dir}\n\n"
            f"{signal}\n"
            f"🕐 *زمان:* `{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}`"
        )

        return msg

    # ═════════════════════════════════════════════════════════
    #  Duplicate Prevention
    # ═════════════════════════════════════════════════════════

    def _cache_key(self, div: Divergence) -> tuple:
        """کلید کش برای یک واگرایی"""
        return (div.symbol, div.timeframe, div.type.name, div.point_b.index)

    def _is_duplicate(self, div: Divergence) -> bool:
        """بررسی تکراری بودن سیگنال"""
        key = self._cache_key(div)
        last_sent = self._signal_cache.get(key)

        if last_sent is None:
            return False

        cooldown = timedelta(minutes=SIGNAL_COOLDOWN_MINUTES)
        return datetime.now() - last_sent < cooldown

    def _mark_sent(self, div: Divergence):
        """ثبت سیگنال ارسال شده"""
        key = self._cache_key(div)
        self._signal_cache[key] = datetime.now()

        # پاکسازی کش قدیمی (بیشتر از ۲۴ ساعت)
        cutoff = datetime.now() - timedelta(hours=24)
        self._signal_cache = {
            k: v for k, v in self._signal_cache.items() if v > cutoff
        }
