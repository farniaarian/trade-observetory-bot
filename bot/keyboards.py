"""
کیبوردهای تعاملی (Inline Keyboard) بات تلگرام
"""
from telegram import InlineKeyboardButton, InlineKeyboardMarkup
from config import AVAILABLE_SYMBOLS, AVAILABLE_TIMEFRAMES, AVAILABLE_DIVERGENCE_TYPES


# ═════════════════════════════════════════════════════════════
#  Callback Data Prefixes
# ═════════════════════════════════════════════════════════════
# هر دکمه یک callback_data دارد با فرمت: PREFIX:VALUE

CB_MENU = "menu"
CB_SYMBOL_TOGGLE = "sym"
CB_TIMEFRAME_TOGGLE = "tf"
CB_DIV_TYPE_TOGGLE = "divtype"
CB_SETTINGS = "settings"
CB_SCAN_NOW = "scan_now"
CB_START_AUTO = "start_auto"
CB_STOP_AUTO = "stop_auto"
CB_SYMBOLS_PAGE = "sym_page"
CB_TIMEFRAMES_PAGE = "tf_page"
CB_DIV_TYPES_PAGE = "divtype_page"
CB_ADD_SYMBOL = "add_sym"
CB_REMOVE_SYMBOL = "rm_sym"
CB_CUSTOM_SYMBOLS = "custom_syms"
CB_BACK = "back"


# ═════════════════════════════════════════════════════════════
#  Main Menu
# ═════════════════════════════════════════════════════════════

def main_menu_keyboard() -> InlineKeyboardMarkup:
    """منوی اصلی بات"""
    buttons = [
        [
            InlineKeyboardButton("🔍 اسکن فوری", callback_data=f"{CB_SCAN_NOW}"),
            InlineKeyboardButton("📊 وضعیت", callback_data=f"{CB_MENU}:status"),
        ],
        [
            InlineKeyboardButton("⚙️ تنظیمات", callback_data=f"{CB_SETTINGS}"),
        ],
    ]
    return InlineKeyboardMarkup(buttons)


# ═════════════════════════════════════════════════════════════
#  Settings Menu
# ═════════════════════════════════════════════════════════════

def settings_keyboard(auto_scan_active: bool = False) -> InlineKeyboardMarkup:
    """منوی تنظیمات"""
    scan_btn = (
        InlineKeyboardButton("⏹ توقف اسکن خودکار", callback_data=CB_STOP_AUTO)
        if auto_scan_active
        else InlineKeyboardButton("▶️ شروع اسکن خودکار", callback_data=CB_START_AUTO)
    )

    buttons = [
        [InlineKeyboardButton("📈 انتخاب نمادها", callback_data=CB_SYMBOLS_PAGE)],
        [InlineKeyboardButton("⏰ انتخاب تایم‌فریم‌ها", callback_data=CB_TIMEFRAMES_PAGE)],
        [InlineKeyboardButton("🔮 نوع واگرایی", callback_data=CB_DIV_TYPES_PAGE)],
        [InlineKeyboardButton("➕ افزودن نماد دلخواه", callback_data=CB_ADD_SYMBOL)],
        [InlineKeyboardButton("➖ حذف نماد دلخواه", callback_data=CB_CUSTOM_SYMBOLS)],
        [scan_btn],
        [InlineKeyboardButton("🔙 بازگشت", callback_data=CB_BACK)],
    ]
    return InlineKeyboardMarkup(buttons)


# ═════════════════════════════════════════════════════════════
#  Symbols Selection
# ═════════════════════════════════════════════════════════════

def symbols_keyboard(
    available: list[str],
    selected: set[str],
) -> InlineKeyboardMarkup:
    """
    لیست نمادها با چک‌باکس برای انتخاب/حذف

    Args:
        available: لیست تمام نمادهای قابل انتخاب
        selected: مجموعه نمادهای فعال شده
    """
    buttons = []

    # نمادها را ۲ تا ۲ تا نمایش بده
    for i in range(0, len(available), 2):
        row = []
        for j in range(i, min(i + 2, len(available))):
            sym = available[j]
            check = "✅" if sym in selected else "◻️"
            row.append(
                InlineKeyboardButton(
                    f"{check} {sym}",
                    callback_data=f"{CB_SYMBOL_TOGGLE}:{sym}",
                )
            )
        buttons.append(row)

    # دکمه بازگشت
    buttons.append([InlineKeyboardButton("🔙 بازگشت به تنظیمات", callback_data=CB_SETTINGS)])

    return InlineKeyboardMarkup(buttons)


# ═════════════════════════════════════════════════════════════
#  Custom Symbols Management (Remove)
# ═════════════════════════════════════════════════════════════

def custom_symbols_keyboard(custom_symbols: list[str]) -> InlineKeyboardMarkup:
    """لیست نمادهای دلخواه برای حذف"""
    buttons = []

    if not custom_symbols:
        buttons.append([InlineKeyboardButton("📭 نماد دلخواهی وجود ندارد", callback_data="noop")])
    else:
        for sym in custom_symbols:
            buttons.append([
                InlineKeyboardButton(
                    f"🗑 حذف {sym}",
                    callback_data=f"{CB_REMOVE_SYMBOL}:{sym}",
                )
            ])

    buttons.append([InlineKeyboardButton("🔙 بازگشت به تنظیمات", callback_data=CB_SETTINGS)])
    return InlineKeyboardMarkup(buttons)


# ═════════════════════════════════════════════════════════════
#  Timeframes Selection
# ═════════════════════════════════════════════════════════════

def timeframes_keyboard(selected: set[str]) -> InlineKeyboardMarkup:
    """لیست تایم‌فریم‌ها با چک‌باکس"""
    buttons = []

    for tf_key, tf_info in AVAILABLE_TIMEFRAMES.items():
        check = "✅" if tf_key in selected else "◻️"
        buttons.append([
            InlineKeyboardButton(
                f"{check} {tf_key} — {tf_info['label']}",
                callback_data=f"{CB_TIMEFRAME_TOGGLE}:{tf_key}",
            )
        ])

    buttons.append([InlineKeyboardButton("🔙 بازگشت به تنظیمات", callback_data=CB_SETTINGS)])
    return InlineKeyboardMarkup(buttons)


# ═════════════════════════════════════════════════════════════
#  Divergence Type Selection
# ═════════════════════════════════════════════════════════════

def divergence_types_keyboard(selected: set[str]) -> InlineKeyboardMarkup:
    """لیست انواع واگرایی با چک‌باکس"""
    buttons = []

    for dt_key, dt_info in AVAILABLE_DIVERGENCE_TYPES.items():
        check = "✅" if dt_key in selected else "◻️"
        buttons.append([
            InlineKeyboardButton(
                f"{check} {dt_info['emoji']} {dt_info['label']}",
                callback_data=f"{CB_DIV_TYPE_TOGGLE}:{dt_key}",
            )
        ])

    buttons.append([InlineKeyboardButton("🔙 بازگشت به تنظیمات", callback_data=CB_SETTINGS)])
    return InlineKeyboardMarkup(buttons)
