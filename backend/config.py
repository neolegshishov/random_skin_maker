import os
from dotenv import load_dotenv

load_dotenv()


class Config:
    """Конфигурация приложения"""
    
    # База данных
    SQLALCHEMY_DATABASE_URI = os.getenv('DATABASE_URL', 'sqlite:///skins.db')
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    
    # Секретный ключ
    SECRET_KEY = os.getenv('SECRET_KEY', 'dev-key-change-in-production')
    
    # Twitch OAuth
    TWITCH_CLIENT_ID = os.getenv('TWITCH_CLIENT_ID')
    TWITCH_CLIENT_SECRET = os.getenv('TWITCH_CLIENT_SECRET')
    TWITCH_REDIRECT_URI = os.getenv('TWITCH_REDIRECT_URI')
    
    # Redis
    REDIS_URL = os.getenv('REDIS_URL', 'redis://localhost:6379/0')
    
    # Boosty
    BOOSTY_API_KEY = os.getenv('BOOSTY_API_KEY')
    BOOSTY_PROJECT_ID = os.getenv('BOOSTY_PROJECT_ID')
    
    # CORS
    FRONTEND_URL = os.getenv('FRONTEND_URL', 'http://localhost:3000')
    
    # Настройки скина
    SKIN_WIDTH = 64
    SKIN_HEIGHT = 64
    
    # Рейт лимиты (в секундах)
    PIXEL_COOLDOWN_DEFAULT = 5  # Обычные пользователи
    PIXEL_COOLDOWN_SUBSCRIBER = 1  # Подписчики
    PIXEL_COOLDOWN_ADMIN = 0  # Админы (без задержки)
    
    # Сокет
    SOCKETIO_CORS_CORS_ORIGINS = [FRONTEND_URL]
