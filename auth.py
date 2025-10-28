import os
import json
import hashlib
import time
from functools import wraps
from flask import session, redirect, url_for, request, jsonify

# Файл для хранения учетных данных
CREDENTIALS_FILE = 'admin_credentials.json'

def load_credentials():
    """Загрузка учетных данных администратора"""
    try:
        with open(CREDENTIALS_FILE, 'r', encoding='utf-8') as f:
            return json.load(f)
    except (FileNotFoundError, json.JSONDecodeError):
        # Создаем учетные данные по умолчанию
        default_credentials = {
            "username": "admin",
            "password_hash": hash_password("admin123"),
            "security_question": "Какой ваш любимый цвет?",
            "security_answer_hash": hash_password("синий"),
            "last_password_change": time.time()
        }
        save_credentials(default_credentials)
        return default_credentials

def save_credentials(credentials):
    """Сохранение учетных данных"""
    try:
        with open(CREDENTIALS_FILE, 'w', encoding='utf-8') as f:
            json.dump(credentials, f, indent=4, ensure_ascii=False)
        return True
    except Exception:
        return False

def hash_password(password):
    """Хеширование пароля"""
    return hashlib.sha256(password.encode('utf-8')).hexdigest()

def verify_password(password, password_hash):
    """Проверка пароля"""
    return hash_password(password) == password_hash

def login_required(f):
    """Декоратор для проверки аутентификации"""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'admin_logged_in' not in session:
            return redirect(url_for('admin_bp.admin_login'))
        return f(*args, **kwargs)
    return decorated_function

def admin_required(f):
    """Декоратор для проверки прав администратора"""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'admin_logged_in' not in session:
            if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                return jsonify({'error': 'Требуется аутентификация'}), 401
            return redirect(url_for('admin_bp.admin_login'))
        return f(*args, **kwargs)
    return decorated_function

def change_password(old_password, new_password):
    """Смена пароля администратора"""
    credentials = load_credentials()
    
    if not verify_password(old_password, credentials['password_hash']):
        return False, "Неверный текущий пароль"
    
    credentials['password_hash'] = hash_password(new_password)
    credentials['last_password_change'] = time.time()
    
    if save_credentials(credentials):
        return True, "Пароль успешно изменен"
    else:
        return False, "Ошибка при сохранении пароля"

def reset_password(security_answer, new_password):
    """Сброс пароля через контрольный вопрос"""
    credentials = load_credentials()
    
    if not verify_password(security_answer, credentials['security_answer_hash']):
        return False, "Неверный ответ на контрольный вопрос"
    
    credentials['password_hash'] = hash_password(new_password)
    credentials['last_password_change'] = time.time()
    
    if save_credentials(credentials):
        return True, "Пароль успешно сброшен"
    else:
        return False, "Ошибка при сохранении пароля"