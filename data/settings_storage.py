"""
ذخیره‌سازی و بارگذاری پایدار تنظیمات کاربر در فایل JSON
"""
import json
import os
import logging

logger = logging.getLogger(__name__)

SETTINGS_FILE = os.environ.get("SETTINGS_FILE", "user_settings.json")


def load_settings() -> dict:
    """بارگذاری تنظیمات ذخیره‌شده از فایل JSON"""
    if os.path.exists(SETTINGS_FILE):
        try:
            with open(SETTINGS_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
                logger.info(f"✅ تنظیمات ذخیره‌شده از {SETTINGS_FILE} بارگذاری شد.")
                return {
                    "symbols": set(data.get("symbols", [])),
                    "timeframes": set(data.get("timeframes", [])),
                    "divergence_types": set(data.get("divergence_types", [])),
                    "custom_symbols": data.get("custom_symbols", []),
                    "all_symbols": data.get("all_symbols", []),
                    "auto_scan": data.get("auto_scan", False),
                    "chat_id": data.get("chat_id"),
                }
        except Exception as e:
            logger.error(f"خطا در خواندن فایل تنظیمات: {e}")
    return {}


def save_settings(user_data: dict):
    """ذخیره تنظیمات فعلی کاربر در فایل JSON"""
    try:
        data = {
            "symbols": list(user_data.get("symbols", [])),
            "timeframes": list(user_data.get("timeframes", [])),
            "divergence_types": list(user_data.get("divergence_types", [])),
            "custom_symbols": user_data.get("custom_symbols", []),
            "all_symbols": user_data.get("all_symbols", []),
            "auto_scan": user_data.get("auto_scan", False),
            "chat_id": user_data.get("chat_id"),
        }
        with open(SETTINGS_FILE, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        logger.debug("💾 تنظیمات کاربر با موفقیت ذخیره شد.")
    except Exception as e:
        logger.error(f"خطا در ذخیره‌سازی تنظیمات: {e}")
