from flask import Blueprint, render_template, request, jsonify, session, redirect, url_for
from auth import load_credentials, verify_password, login_required, admin_required, change_password, reset_password
from config import load_config, save_config

admin_bp = Blueprint('admin_bp', __name__, template_folder='templates/admin')

@admin_bp.route('/')
@admin_required
def admin_dashboard():
    """Главная страница админки"""
    config = load_config()
    return render_template('dashboard.html', config=config)

@admin_bp.route('/login', methods=['GET', 'POST'])
def admin_login():
    """Страница входа в админку"""
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        
        credentials = load_credentials()
        
        if username == credentials['username'] and verify_password(password, credentials['password_hash']):
            session['admin_logged_in'] = True
            session['admin_username'] = username
            
            if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                return jsonify({'success': True, 'redirect': url_for('admin_bp.admin_dashboard')})
            return redirect(url_for('admin_bp.admin_dashboard'))
        else:
            error = "Неверное имя пользователя или пароль"
            if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                return jsonify({'success': False, 'error': error})
    
    credentials = load_credentials()
    return render_template('login.html', security_question=credentials['security_question'])

@admin_bp.route('/logout')
def admin_logout():
    """Выход из админки"""
    session.clear()
    return redirect(url_for('admin_bp.admin_login'))

@admin_bp.route('/settings', methods=['GET', 'POST'])
@admin_required
def admin_settings():
    """Настройки системы"""
    config = load_config()
    
    if request.method == 'POST':
        # Обновление API ключа
        new_api_key = request.form.get('maxma_api_key')
        if new_api_key:
            config['maxma_api_key'] = new_api_key
        
        # Обновление доступных скидок
        discounts_str = request.form.get('available_discounts', '')
        if discounts_str:
            try:
                discounts = [int(d.strip()) for d in discounts_str.split(',') if d.strip().isdigit()]
                config['available_discounts'] = sorted(discounts)
            except ValueError:
                pass
        
        if save_config(config):
            message = "Настройки успешно сохранены"
            if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                return jsonify({'success': True, 'message': message})
        else:
            error = "Ошибка при сохранении настроек"
            if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                return jsonify({'success': False, 'error': error})
    
    return render_template('settings.html', config=config)

@admin_bp.route('/change-password', methods=['GET', 'POST'])
@admin_required
def change_admin_password():
    """Смена пароля администратора"""
    credentials = load_credentials()
    
    if request.method == 'POST':
        old_password = request.form.get('old_password')
        new_password = request.form.get('new_password')
        confirm_password = request.form.get('confirm_password')
        
        if new_password != confirm_password:
            error = "Новые пароли не совпадают"
            if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                return jsonify({'success': False, 'error': error})
            return render_template('change_password.html', error=error)
        
        success, message = change_password(old_password, new_password)
        
        if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
            return jsonify({'success': success, 'message': message})
        
        if success:
            return redirect(url_for('admin_bp.admin_dashboard'))
        else:
            return render_template('change_password.html', error=message)
    
    return render_template('change_password.html', security_question=credentials['security_question'])

@admin_bp.route('/reset-password', methods=['POST'])
def reset_admin_password():
    """Сброс пароля через контрольный вопрос"""
    security_answer = request.form.get('security_answer')
    new_password = request.form.get('new_password')
    confirm_password = request.form.get('confirm_password')
    
    if new_password != confirm_password:
        return jsonify({'success': False, 'error': "Новые пароли не совпадают"})
    
    success, message = reset_password(security_answer, new_password)
    return jsonify({'success': success, 'message': message})

@admin_bp.route('/api/settings', methods=['GET'])
@admin_required
def get_settings():
    """API для получения настроек"""
    config = load_config()
    return jsonify(config)