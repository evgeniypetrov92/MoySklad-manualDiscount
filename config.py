# config.py
import json
import logging

logger = logging.getLogger(__name__)

CONFIG_FILE = 'config.json'

def load_config():
    """Загрузка конфигурации из JSON файла"""
    try:
        with open(CONFIG_FILE, 'r', encoding='utf-8') as f:
            return json.load(f)
    except (FileNotFoundError, json.JSONDecodeError):
        # Конфигурация по умолчанию
        default_config = {
            "maxma_api_key": "11d-3b51-4205",
            "available_discounts": [5, 10, 15, 20, 25, 30, 35, 40, 45, 50, 55, 60, 65, 70, 75, 80, 85, 90, 95, 100],
            "admin_settings": {
                "max_login_attempts": 3,
                "session_timeout": 3600
            }
        }
        save_config(default_config)
        return default_config

def save_config(config):
    """Сохранение конфигурации в JSON файл"""
    try:
        with open(CONFIG_FILE, 'w', encoding='utf-8') as f:
            json.dump(config, f, indent=4, ensure_ascii=False)
        return True
    except Exception as e:
        logger.error(f"Ошибка сохранения конфигурации: {str(e)}")
        return False