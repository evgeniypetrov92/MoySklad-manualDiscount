import os
import logging
import re
import json
from flask import Flask, render_template, request, jsonify
from flask_cors import CORS
import requests
from dotenv import load_dotenv

# Загрузка переменных окружения
load_dotenv()

app = Flask(__name__)
app.secret_key = os.getenv('SECRET_KEY', 'dev-secret-key-2024')
CORS(app)

# Настройка логирования
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = app.logger

# Импортируем после создания app чтобы избежать циклического импорта
from admin_routes import admin_bp
from config import load_config, save_config

# Регистрация blueprint админки
app.register_blueprint(admin_bp, url_prefix='/admin')

class MaxmaAPI:
    def __init__(self):
        self.config = load_config()
        self.base_url = "https://api.maxma.com/update-client"
        self.update_headers()
    
    def update_headers(self):
        """Обновление заголовков с текущим API ключом"""
        self.headers = {
            'Content-Type': 'application/json',
            'Accept': 'application/json',
            'Cache-Control': 'no-cache',
            'X-Processing-Key': self.config.get('maxma_api_key', '11d-3b51-4205')
        }
    
    def update_client_discount(self, phone_number, discount_percent):
        """
        Обновление скидки клиента в системе Maxma
        
        Важно: поле "procent" должно быть строкой, а не числом!
        """
        # Формируем payload с правильным форматом
        payload = {
            "phoneNumber": phone_number,
            "client": {
                "extraFields": {
                    "procent": str(discount_percent)  # Преобразуем в строку!
                }
            }
        }
        
        try:
            logger.info(f"Отправка запроса в Maxma API: {json.dumps(payload, ensure_ascii=False)}")
            
            response = requests.post(
                self.base_url,
                headers=self.headers,
                json=payload,
                timeout=10
            )
            
            logger.info(f"Ответ от Maxma API: Status={response.status_code}, Headers={dict(response.headers)}")
            
            if response.status_code == 200:
                response_data = response.json() if response.text else {}
                logger.info(f"Успешный ответ: {response_data}")
                return {
                    "success": True,
                    "message": "Скидка успешно обновлена",
                    "data": response_data
                }
            else:
                error_text = response.text
                logger.error(f"Ошибка API: {response.status_code} - {error_text}")
                return {
                    "success": False,
                    "message": f"Ошибка API: {response.status_code} - {error_text}",
                    "status_code": response.status_code
                }
                
        except requests.exceptions.Timeout:
            logger.error("Таймаут при подключении к Maxma API")
            return {
                "success": False,
                "message": "Таймаут при подключении к серверу"
            }
        except requests.exceptions.ConnectionError:
            logger.error("Ошибка подключения к Maxma API")
            return {
                "success": False,
                "message": "Не удалось подключиться к серверу"
            }
        except Exception as e:
            logger.error(f"Ошибка при запросе к Maxma API: {str(e)}")
            return {
                "success": False,
                "message": f"Ошибка: {str(e)}"
            }

# Инициализация API клиента
maxma_api = MaxmaAPI()

def normalize_phone_number(phone):
    """
    Нормализация номера телефона к формату +7XXXXXXXXXX
    """
    digits = re.sub(r'\D', '', phone)
    
    if digits.startswith('8') and len(digits) == 11:
        return '+7' + digits[1:]
    elif digits.startswith('7') and len(digits) == 11:
        return '+' + digits
    elif len(digits) == 10:
        return '+7' + digits
    else:
        return None

@app.route('/')
def index():
    """Главная страница с интерфейсом управления скидками"""
    config = load_config()
    available_discounts = config.get('available_discounts', [5, 7, 9, 11, 15, 20, 25])
    return render_template('index.html', available_discounts=available_discounts)

@app.route('/api/update-discount', methods=['POST'])
def update_discount():
    """
    API endpoint для обновления скидки клиента
    """
    try:
        data = request.get_json()
        
        if not data:
            return jsonify({
                "success": False,
                "message": "Отсутствуют данные в запросе"
            }), 400
        
        phone_number = data.get('phoneNumber')
        discount_percent = data.get('discountPercent')
        
        if not phone_number:
            return jsonify({
                "success": False,
                "message": "Не указан номер телефона"
            }), 400
        
        if discount_percent is None:
            return jsonify({
                "success": False,
                "message": "Не указан процент скидки"
            }), 400
        
        # Нормализация номера телефона
        normalized_phone = normalize_phone_number(phone_number)
        if not normalized_phone:
            return jsonify({
                "success": False,
                "message": "Неверный формат номера телефона"
            }), 400
        
        # Проверка доступности скидки
        config = load_config()
        available_discounts = config.get('available_discounts', [])
        
        # Для применения скидки проверяем, что значение есть в списке доступных
        if discount_percent != 'false':
            try:
                discount_value = int(discount_percent)
                if discount_value not in available_discounts:
                    return jsonify({
                        "success": False,
                        "message": f"Скидка {discount_percent}% не доступна. Доступные скидки: {', '.join(map(str, available_discounts))}%"
                    }), 400
            except ValueError:
                return jsonify({
                    "success": False,
                    "message": "Неверный формат скидки"
                }), 400
        
        # Обновляем заголовки на случай изменения API ключа
        maxma_api.config = load_config()
        maxma_api.update_headers()
        
        # Отправка запроса в Maxma API
        result = maxma_api.update_client_discount(normalized_phone, discount_percent)
        
        if result['success']:
            return jsonify(result), 200
        else:
            return jsonify(result), 500
            
    except Exception as e:
        logger.error(f"Ошибка в обработчике update-discount: {str(e)}")
        return jsonify({
            "success": False,
            "message": f"Внутренняя ошибка сервера: {str(e)}"
        }), 500

@app.route('/api/get-config')
def get_config():
    """API для получения текущей конфигурации"""
    config = load_config()
    return jsonify({
        "available_discounts": config.get('available_discounts', [])
    })

@app.route('/api/debug-request', methods=['POST'])
def debug_request():
    """
    Endpoint для отладки - показывает какой JSON будет отправлен в Maxma
    """
    try:
        data = request.get_json()
        
        phone_number = data.get('phoneNumber')
        discount_percent = data.get('discountPercent')
        
        normalized_phone = normalize_phone_number(phone_number) if phone_number else None
        
        debug_payload = {
            "phoneNumber": normalized_phone,
            "client": {
                "extraFields": {
                    "procent": str(discount_percent) if discount_percent else None
                }
            }
        }
        
        return jsonify({
            "debug": True,
            "payload": debug_payload,
            "payload_json": json.dumps(debug_payload, ensure_ascii=False, indent=2)
        })
        
    except Exception as e:
        return jsonify({
            "debug": True,
            "error": str(e)
        })

@app.route('/api/health', methods=['GET'])
def health_check():
    """Проверка здоровья API"""
    return jsonify({
        "status": "healthy",
        "service": "Discount Manager API",
        "version": "1.0.0"
    })

if __name__ == '__main__':
    debug_mode = os.getenv('FLASK_DEBUG', 'True').lower() == 'true'
    port = int(os.getenv('FLASK_PORT', 5000))
    
    logger.info(f"Запуск приложения на порту {port}, debug={debug_mode}")
    
    app.run(
        host='0.0.0.0',
        port=port,
        debug=debug_mode
    )