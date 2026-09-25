"""
هندلرهای دستورات و callback‌های بات تلگرام
شامل مدیریت نمادهای دلخواه (اضافه/حذف)
"""
import asyncio
import logging
from datetime import datetime
from telegram.error import TimedOut, NetworkError

from telegram import Update
from telegram.ext import (
    ContextTypes,
    CommandHandler,
    CallbackQueryHandler,
    MessageHandler,
    ConversationHandler,
    filters,
)

from config import (
    AVAILABLE_SYMBOLS, DEFAULT_SYMBOLS, DEFAULT_TIMEFRAMES,
    AVAILABLE_TIMEFRAMES, YFINANCE_SYMBOL_MAP,
    DEFAULT_DIVERGENCE_TYPES, AVAILABLE_DIVERGENCE_TYPES,
)
from data.settings_storage import load_settings, save_settings
from bot.keyboards import (
    main_menu_keyboard, settings_keyboard, symbols_keyboard,
    timeframes_keyboard, custom_symbols_keyboard,
    divergence_types_keyboard,
    CB_MENU, CB_SYMBOL_TOGGLE, CB_TIMEFRAME_TOGGLE,
    CB_DIV_TYPE_TOGGLE,
    CB_SETTINGS, CB_SCAN_NOW, CB_START_AUTO, CB_STOP_AUTO,
    CB_SYMBOLS_PAGE, CB_TIMEFRAMES_PAGE, CB_DIV_TYPES_PAGE,
    CB_ADD_SYMBOL, CB_REMOVE_SYMBOL, CB_CUSTOM_SYMBOLS, CB_BACK,
)

logger = logging.getLogger(__name__)

# ═════════════════════════════════════════════════════════════
#  User State Management
# ═════════════════════════════════════════════════════════════
# وضعیت هر کاربر (in-memory)

# ConversationHandler states
WAITING_FOR_SYMBOL = 1


def get_user_data(context: ContextTypes.DEFAULT_TYPE) -> dict:
    """دریافت یا ایجاد دیتای کاربر با بارگذاری پایدار از فایل JSON"""
    if "initialized" not in context.user_data:
        saved = load_settings()
        
        # بارگذاری نمادها
        if saved.get("symbols") and len(saved["symbols"]) > 0:
            context.user_data["symbols"] = saved["symbols"]
        else:
            context.user_data["symbols"] = set(DEFAULT_SYMBOLS)

        # بارگذاری تایم‌فریم‌ها
        if saved.get("timeframes") and len(saved["timeframes"]) > 0:
            context.user_data["timeframes"] = set(saved["timeframes"]) | set(DEFAULT_TIMEFRAMES)
        else:
            context.user_data["timeframes"] = set(DEFAULT_TIMEFRAMES)

        # بارگذاری نوع واگرایی
        if saved.get("divergence_types") and len(saved["divergence_types"]) > 0:
            context.user_data["divergence_types"] = set(saved["divergence_types"]) | set(DEFAULT_DIVERGENCE_TYPES)
        else:
            context.user_data["divergence_types"] = set(DEFAULT_DIVERGENCE_TYPES)

        # بارگذاری نمادهای دلخواه
        context.user_data["custom_symbols"] = saved.get("custom_symbols", [])

        # لیست کامل نمادها
        all_syms = list(AVAILABLE_SYMBOLS)
        for cs in context.user_data["custom_symbols"]:
            if cs not in all_syms:
                all_syms.append(cs)
        context.user_data["all_symbols"] = all_syms

        context.user_data["auto_scan"] = saved.get("auto_scan", False)
        context.user_data["chat_id"] = saved.get("chat_id")
        context.user_data["last_scan"] = None
        context.user_data["initialized"] = True

    return context.user_data


# ═════════════════════════════════════════════════════════════
#  Command Handlers
# ═════════════════════════════════════════════════════════════

async def cmd_start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """هندلر دستور /start — خوش‌آمدگویی اول بدون پاک کردن تنظیمات"""
    data = get_user_data(context)
    if update.effective_chat:
        data["chat_id"] = update.effective_chat.id
        save_settings(data)

    welcome = (
        "🤖 *بات تشخیص واگرایی RSI فارکس*\n\n"
        "سلام! این بات نمادهای فارکس رو به‌صورت لایو بررسی می‌کنه "
        "و واگرایی بین نمودار قیمت و RSI رو شناسایی می‌کنه.\n\n"
        "📌 *دستورات سریع:*\n"
        "• `/panel` یا `/menu` — نمایش پنل اصلی\n"
        "• `/settings` — تنظیمات نمادها و تایم‌فریم‌ها\n"
        "• `/scan` — اسکن فوری مارکت\n"
        "• `/status` — وضعیت بات\n\n"
        "از منوی زیر شروع کنید 👇"
    )

    await update.message.reply_text(
        welcome,
        parse_mode="Markdown",
        reply_markup=main_menu_keyboard(),
    )


async def cmd_panel(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """هندلر دستور /panel یا /menu — نمایش مستقیم پنل اصلی بدون ریست کردن تنظیمات"""
    data = get_user_data(context)
    if update.effective_chat:
        data["chat_id"] = update.effective_chat.id
        save_settings(data)

    await update.message.reply_text(
        "🎛 *پنل اصلی بات واگرایی RSI*\nگزینه مورد نظر خود را انتخاب کنید:",
        parse_mode="Markdown",
        reply_markup=main_menu_keyboard(),
    )


async def cmd_settings(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """هندلر دستور /settings — نمایش مستقیم منوی تنظیمات"""
    data = get_user_data(context)
    if update.effective_chat:
        data["chat_id"] = update.effective_chat.id
        save_settings(data)

    symbols_list = ", ".join(sorted(data["symbols"])) or "هیچ‌کدام"
    tfs_list = ", ".join(sorted(data["timeframes"])) or "هیچ‌کدام"
    custom_list = ", ".join(data["custom_symbols"]) if data["custom_symbols"] else "—"
    div_types_list = ", ".join(
        AVAILABLE_DIVERGENCE_TYPES[dt]["label"]
        for dt in sorted(data.get("divergence_types", set()))
        if dt in AVAILABLE_DIVERGENCE_TYPES
    ) or "هیچ‌کدام"

    text = (
        "⚙️ *تنظیمات فعلی شما*\n\n"
        f"📈 *نمادهای فعال:* {symbols_list}\n"
        f"⏰ *تایم‌فریم‌ها:* {tfs_list}\n"
        f"🔮 *نوع واگرایی:* {div_types_list}\n"
        f"➕ *نمادهای دلخواه:* {custom_list}\n"
        f"🔄 *اسکن خودکار:* {'فعال ✅' if data['auto_scan'] else 'غیرفعال ❌'}\n"
    )

    await update.message.reply_text(
        text,
        parse_mode="Markdown",
        reply_markup=settings_keyboard(data["auto_scan"]),
    )


async def cmd_scan(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """هندلر دستور /scan — اسکن فوری"""
    await _do_scan(update, context, is_callback=False)


async def cmd_status(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """هندلر دستور /status"""
    data = get_user_data(context)
    await _show_status(update, context, data, is_callback=False)


# ═════════════════════════════════════════════════════════════
#  Callback Query Handler
# ═════════════════════════════════════════════════════════════

async def callback_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """هندلر اصلی callback query از دکمه‌های اینلاین"""
    query = update.callback_query
    await query.answer()

    data = get_user_data(context)
    if update.effective_chat:
        data["chat_id"] = update.effective_chat.id
    cb_data = query.data

    # ─── Main Menu ───
    if cb_data == CB_BACK:
        await query.edit_message_text(
            "🏠 *منوی اصلی*\nیکی از گزینه‌ها رو انتخاب کنید:",
            parse_mode="Markdown",
            reply_markup=main_menu_keyboard(),
        )

    # ─── Status ───
    elif cb_data == f"{CB_MENU}:status":
        await _show_status(update, context, data, is_callback=True)

    # ─── Settings ───
    elif cb_data == CB_SETTINGS:
        await _show_settings(query, data)

    # ─── Symbols Page ───
    elif cb_data == CB_SYMBOLS_PAGE:
        await query.edit_message_text(
            "📈 *انتخاب نمادها*\nروی هر نماد بزن تا فعال/غیرفعال بشه:",
            parse_mode="Markdown",
            reply_markup=symbols_keyboard(data["all_symbols"], data["symbols"]),
        )

    # ─── Toggle Symbol ───
    elif cb_data.startswith(f"{CB_SYMBOL_TOGGLE}:"):
        symbol = cb_data.split(":")[1]
        if symbol in data["symbols"]:
            data["symbols"].discard(symbol)
        else:
            data["symbols"].add(symbol)

        save_settings(data)
        await query.edit_message_reply_markup(
            reply_markup=symbols_keyboard(data["all_symbols"], data["symbols"]),
        )

    # ─── Timeframes Page ───
    elif cb_data == CB_TIMEFRAMES_PAGE:
        await query.edit_message_text(
            "⏰ *انتخاب تایم‌فریم‌ها*\nروی هر تایم‌فریم بزن تا فعال/غیرفعال بشه:",
            parse_mode="Markdown",
            reply_markup=timeframes_keyboard(data["timeframes"]),
        )

    # ─── Toggle Timeframe ───
    elif cb_data.startswith(f"{CB_TIMEFRAME_TOGGLE}:"):
        tf = cb_data.split(":")[1]
        if tf in data["timeframes"]:
            data["timeframes"].discard(tf)
        else:
            data["timeframes"].add(tf)

        save_settings(data)
        await query.edit_message_reply_markup(
            reply_markup=timeframes_keyboard(data["timeframes"]),
        )

    # ─── Divergence Types Page ───
    elif cb_data == CB_DIV_TYPES_PAGE:
        await query.edit_message_text(
            "🔮 *انتخاب نوع واگرایی*\n"
            "انتخاب کنید کدام نوع واگرایی نمایش داده بشه:\n\n"
            "📊 *معمولی (Regular)* — سیگنال بازگشت روند\n"
            "🔮 *مخفی (Hidden)* — سیگنال ادامه روند",
            parse_mode="Markdown",
            reply_markup=divergence_types_keyboard(data.get("divergence_types", set())),
        )

    # ─── Toggle Divergence Type ───
    elif cb_data.startswith(f"{CB_DIV_TYPE_TOGGLE}:"):
        dt = cb_data.split(":")[1]
        div_types = data.get("divergence_types", set())
        if dt in div_types:
            div_types.discard(dt)
        else:
            div_types.add(dt)
        data["divergence_types"] = div_types

        save_settings(data)
        await query.edit_message_reply_markup(
            reply_markup=divergence_types_keyboard(data["divergence_types"]),
        )

    # ─── Add Custom Symbol (prompt user) ───
    elif cb_data == CB_ADD_SYMBOL:
        context.user_data["awaiting_symbol"] = True
        await query.edit_message_text(
            "➕ *افزودن نماد دلخواه*\n\n"
            "نماد مورد نظرت رو بنویس (مثلاً `EURCHF` یا `NZDCAD`).\n\n"
            "⚠️ *توجه:* نماد باید در فرمت فارکس باشه (۶ حرف بدون فاصله).\n"
            "برای طلا از `XAUUSD` و برای نقره از `XAGUSD` استفاده کن.\n\n"
            "برای لغو بنویس: /cancel",
            parse_mode="Markdown",
        )

    # ─── Custom Symbols List (for removal) ───
    elif cb_data == CB_CUSTOM_SYMBOLS:
        await query.edit_message_text(
            "➖ *حذف نمادهای دلخواه*\nنماد مورد نظرت رو برای حذف انتخاب کن:",
            parse_mode="Markdown",
            reply_markup=custom_symbols_keyboard(data["custom_symbols"]),
        )

    # ─── Remove Custom Symbol ───
    elif cb_data.startswith(f"{CB_REMOVE_SYMBOL}:"):
        symbol = cb_data.split(":")[1]
        if symbol in data["custom_symbols"]:
            data["custom_symbols"].remove(symbol)
        if symbol in data["all_symbols"] and symbol not in AVAILABLE_SYMBOLS:
            data["all_symbols"].remove(symbol)
        data["symbols"].discard(symbol)
        # حذف از مپینگ yfinance اگر موجود بود
        if symbol in YFINANCE_SYMBOL_MAP:
            # فقط از لوکال حذف نمی‌کنیم — ماژول config تغییر نمی‌کنه
            pass

        save_settings(data)
        await query.edit_message_text(
            f"✅ نماد *{symbol}* با موفقیت حذف شد!",
            parse_mode="Markdown",
            reply_markup=custom_symbols_keyboard(data["custom_symbols"]),
        )

    # ─── Scan Now ───
    elif cb_data == CB_SCAN_NOW:
        await _do_scan(update, context, is_callback=True)

    # ─── Start Auto Scan ───
    elif cb_data == CB_START_AUTO:
        data["auto_scan"] = True
        save_settings(data)
        # شروع اسکنر از طریق scanner module
        scanner = context.bot_data.get("scanner")
        if scanner:
            await scanner.start(context)

        await query.edit_message_text(
            "▶️ *اسکن خودکار فعال شد!*\n"
            "واگرایی‌های یافت شده به‌صورت خودکار ارسال می‌شن.",
            parse_mode="Markdown",
            reply_markup=settings_keyboard(auto_scan_active=True),
        )

    # ─── Stop Auto Scan ───
    elif cb_data == CB_STOP_AUTO:
        data["auto_scan"] = False
        save_settings(data)
        scanner = context.bot_data.get("scanner")
        if scanner:
            scanner.stop()

        await query.edit_message_text(
            "⏹ *اسکن خودکار متوقف شد.*",
            parse_mode="Markdown",
            reply_markup=settings_keyboard(auto_scan_active=False),
        )

    # ─── No-op (empty buttons) ───
    elif cb_data == "noop":
        pass


# ═════════════════════════════════════════════════════════════
#  Message Handler — Add Custom Symbol
# ═════════════════════════════════════════════════════════════

async def handle_text_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """هندلر پیام متنی — برای افزودن نماد دلخواه"""
    data = get_user_data(context)

    # بررسی آیا منتظر نماد دلخواه هستیم
    if not context.user_data.get("awaiting_symbol"):
        return

    text = update.message.text.strip().upper()

    # لغو
    if text == "/CANCEL":
        context.user_data["awaiting_symbol"] = False
        await update.message.reply_text(
            "❌ عملیات لغو شد.",
            reply_markup=main_menu_keyboard(),
        )
        return

    # اعتبارسنجی نماد
    if len(text) < 3 or len(text) > 10:
        await update.message.reply_text(
            "⚠️ نماد باید بین ۳ تا ۱۰ حرف باشد. دوباره تلاش کن یا /cancel بزن.",
        )
        return

    if not text.isalpha():
        await update.message.reply_text(
            "⚠️ نماد فقط باید شامل حروف انگلیسی باشد. دوباره تلاش کن یا /cancel بزن.",
        )
        return

    # بررسی تکراری نبودن
    if text in data["all_symbols"]:
        context.user_data["awaiting_symbol"] = False
        await update.message.reply_text(
            f"ℹ️ نماد *{text}* قبلاً وجود داره!\n"
            "از منوی تنظیمات فعالش کن.",
            parse_mode="Markdown",
            reply_markup=main_menu_keyboard(),
        )
        return

    # اضافه کردن نماد
    data["custom_symbols"].append(text)
    data["all_symbols"].append(text)
    data["symbols"].add(text)

    # ساخت مپینگ yfinance به‌صورت خودکار
    yf_symbol = _guess_yfinance_symbol(text)

    context.user_data["awaiting_symbol"] = False
    save_settings(data)

    await update.message.reply_text(
        f"✅ نماد *{text}* با موفقیت اضافه و فعال شد!\n\n"
        f"🔗 نماد yfinance: `{yf_symbol}`\n\n"
        "📌 اگر داده‌ای دریافت نشد، ممکنه نماد در yfinance موجود نباشه.",
        parse_mode="Markdown",
        reply_markup=main_menu_keyboard(),
    )


def _guess_yfinance_symbol(symbol: str) -> str:
    """حدس زدن نماد yfinance بر اساس نماد فارکس یا کمودیتی"""
    # اگر قبلاً در مپینگ هست
    if symbol in YFINANCE_SYMBOL_MAP:
        return YFINANCE_SYMBOL_MAP[symbol]

    # نمادهای خاص (طلا، مس، نفت، کریپتو)
    commodity_map = {
        "XAUUSD": "GC=F",
        "XAGUSD": "SI=F",
        "XAUEUR": "GC=F",
        "COPPER": "HG=F",
        "XCUUSD": "HG=F",
        "USOUSD": "CL=F",
        "WTI":    "CL=F",
        "BRENT":  "BZ=F",
        "BTCUSD": "BTC-USD",
        "ETHUSD": "ETH-USD",
    }
    if symbol in commodity_map:
        yf = commodity_map[symbol]
        YFINANCE_SYMBOL_MAP[symbol] = yf
        return yf

    # فارکس عادی — فرمت: XXXYYY=X
    yf = f"{symbol}=X"
    YFINANCE_SYMBOL_MAP[symbol] = yf
    return yf


async def cmd_cancel(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """هندلر دستور /cancel"""
    context.user_data["awaiting_symbol"] = False
    await update.message.reply_text(
        "❌ عملیات لغو شد.",
        reply_markup=main_menu_keyboard(),
    )


# ═════════════════════════════════════════════════════════════
#  Helper Functions
# ═════════════════════════════════════════════════════════════

async def _show_settings(query, data):
    """نمایش منوی تنظیمات"""
    symbols_list = ", ".join(sorted(data["symbols"])) or "هیچ‌کدام"
    tfs_list = ", ".join(sorted(data["timeframes"])) or "هیچ‌کدام"
    custom_list = ", ".join(data["custom_symbols"]) if data["custom_symbols"] else "—"
    div_types_list = ", ".join(
        AVAILABLE_DIVERGENCE_TYPES[dt]["label"]
        for dt in sorted(data.get("divergence_types", set()))
        if dt in AVAILABLE_DIVERGENCE_TYPES
    ) or "هیچ‌کدام"

    text = (
        "⚙️ *تنظیمات*\n\n"
        f"📈 *نمادهای فعال:* {symbols_list}\n"
        f"⏰ *تایم‌فریم‌ها:* {tfs_list}\n"
        f"🔮 *نوع واگرایی:* {div_types_list}\n"
        f"➕ *نمادهای دلخواه:* {custom_list}\n"
        f"🔄 *اسکن خودکار:* {'فعال ✅' if data['auto_scan'] else 'غیرفعال ❌'}\n"
    )

    await query.edit_message_text(
        text,
        parse_mode="Markdown",
        reply_markup=settings_keyboard(data["auto_scan"]),
    )


async def _show_status(update, context, data, is_callback=False):
    """نمایش وضعیت"""
    symbols_count = len(data["symbols"])
    tfs_count = len(data["timeframes"])
    last_scan = data.get("last_scan")
    last_scan_str = last_scan.strftime("%Y-%m-%d %H:%M:%S") if last_scan else "هنوز اسکن نشده"
    div_types = data.get("divergence_types", set())
    div_types_str = ", ".join(
        AVAILABLE_DIVERGENCE_TYPES[dt]["label"]
        for dt in sorted(div_types)
        if dt in AVAILABLE_DIVERGENCE_TYPES
    ) or "هیچ‌کدام"

    text = (
        "📊 *وضعیت بات*\n\n"
        f"📈 نمادهای فعال: *{symbols_count}* عدد\n"
        f"⏰ تایم‌فریم‌ها: *{tfs_count}* عدد\n"
        f"🔮 نوع واگرایی: *{div_types_str}*\n"
        f"🔄 اسکن خودکار: *{'فعال ✅' if data['auto_scan'] else 'غیرفعال ❌'}*\n"
        f"🕐 آخرین اسکن: *{last_scan_str}*\n"
    )

    if is_callback:
        await update.callback_query.edit_message_text(
            text, parse_mode="Markdown", reply_markup=main_menu_keyboard()
        )
    else:
        await update.message.reply_text(
            text, parse_mode="Markdown", reply_markup=main_menu_keyboard()
        )


async def _do_scan(update, context, is_callback=False):
    """اجرای اسکن فوری"""
    data = get_user_data(context)

    if not data["symbols"]:
        text = "⚠️ هیچ نمادی انتخاب نشده! از تنظیمات نمادها رو انتخاب کن."
        if is_callback:
            await update.callback_query.edit_message_text(
                text, reply_markup=settings_keyboard(data["auto_scan"])
            )
        else:
            await update.message.reply_text(text, reply_markup=settings_keyboard(data["auto_scan"]))
        return

    if not data["timeframes"]:
        text = "⚠️ هیچ تایم‌فریمی انتخاب نشده! از تنظیمات تایم‌فریم رو انتخاب کن."
        if is_callback:
            await update.callback_query.edit_message_text(
                text, reply_markup=settings_keyboard(data["auto_scan"])
            )
        else:
            await update.message.reply_text(text, reply_markup=settings_keyboard(data["auto_scan"]))
        return

    div_types = data.get("divergence_types", set())
    if not div_types:
        text = "⚠️ هیچ نوع واگرایی‌ای انتخاب نشده! از تنظیمات نوع واگرایی رو انتخاب کن."
        if is_callback:
            await update.callback_query.edit_message_text(
                text, reply_markup=settings_keyboard(data["auto_scan"])
            )
        else:
            await update.message.reply_text(text, reply_markup=settings_keyboard(data["auto_scan"]))
        return

    # نمایش پیام در حال اسکن
    div_types_label = " + ".join(
        AVAILABLE_DIVERGENCE_TYPES[dt]["label"]
        for dt in sorted(div_types)
        if dt in AVAILABLE_DIVERGENCE_TYPES
    )
    scanning_text = (
        "🔍 *در حال اسکن...*\n\n"
        f"📈 نمادها: {', '.join(sorted(data['symbols']))}\n"
        f"⏰ تایم‌فریم‌ها: {', '.join(sorted(data['timeframes']))}\n"
        f"🔮 نوع واگرایی: {div_types_label}\n\n"
        "⏳ لطفاً صبر کنید..."
    )

    if is_callback:
        await update.callback_query.edit_message_text(scanning_text, parse_mode="Markdown")
    else:
        await update.message.reply_text(scanning_text, parse_mode="Markdown")

    # اجرای اسکن واقعی
    scanner = context.bot_data.get("scanner")
    if scanner:
        results = await scanner.scan_once(
            symbols=list(data["symbols"]),
            timeframes=list(data["timeframes"]),
            divergence_types=div_types,
        )

        data["last_scan"] = datetime.now()

        if results:
            chat_id = update.callback_query.message.chat_id if is_callback else update.message.chat_id
            for msg in results:
                try:
                    await context.bot.send_message(
                        chat_id=chat_id,
                        text=msg,
                        parse_mode="Markdown",
                    )
                except (TimedOut, NetworkError) as e:
                    logger.warning(f"تایم‌اوت شبکه هنگام ارسال سیگنال، دوباره تلاش می‌شود: {e}")
                    await asyncio.sleep(1.0)
                    try:
                        await context.bot.send_message(
                            chat_id=chat_id,
                            text=msg,
                            parse_mode="Markdown",
                        )
                    except Exception as ex:
                        logger.error(f"خطا در ارسال سیگنال: {ex}")
                except Exception as e:
                    logger.error(f"خطا در ارسال سیگنال: {e}")
                
                await asyncio.sleep(0.3)

            summary = f"✅ اسکن تمام شد! *{len(results)}* واگرایی یافت شد."
        else:
            summary = "✅ اسکن تمام شد. واگرایی‌ای یافت نشد."

        if is_callback:
            await context.bot.send_message(
                chat_id=update.callback_query.message.chat_id,
                text=summary,
                parse_mode="Markdown",
                reply_markup=main_menu_keyboard(),
            )
        else:
            await update.message.reply_text(
                summary, parse_mode="Markdown", reply_markup=main_menu_keyboard()
            )
    else:
        error_text = "❌ اسکنر راه‌اندازی نشده. بات رو ری‌استارت کنید."
        if is_callback:
            await context.bot.send_message(
                chat_id=update.callback_query.message.chat_id,
                text=error_text,
                reply_markup=main_menu_keyboard(),
            )
        else:
            await update.message.reply_text(error_text, reply_markup=main_menu_keyboard())


# ═════════════════════════════════════════════════════════════
#  Register Handlers
# ═════════════════════════════════════════════════════════════

def get_handlers() -> list:
    """لیست تمام هندلرهای بات"""
    return [
        CommandHandler("start", cmd_start),
        CommandHandler("panel", cmd_panel),
        CommandHandler("menu", cmd_panel),
        CommandHandler("settings", cmd_settings),
        CommandHandler("scan", cmd_scan),
        CommandHandler("status", cmd_status),
        CommandHandler("cancel", cmd_cancel),
        CallbackQueryHandler(callback_handler),
        MessageHandler(filters.TEXT & ~filters.COMMAND, handle_text_message),
    ]
