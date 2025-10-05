import os
from dotenv import load_dotenv

# Загружаем переменные из .env файла
load_dotenv()

class Config:
    """Конфигурация приложения"""
    
    # Telegram Bot Token
    TELEGRAM_TOKEN = os.getenv('TELEGRAM_TOKEN')
    
    # Google Gemini API Key
    API_KEY = os.getenv('API_KEY')
    
    # Admin IDs (можно несколько через запятую)
    ADMIN_IDS = [int(x.strip()) for x in os.getenv('ADMIN_IDS', '').split(',') if x.strip()]
    
    # Gemini API settings
    GEMINI_URL = "https://generativelanguage.googleapis.com/v1beta/models/gemini-2.0-flash:generateContent"
    
    # Bot settings
    BOT_NAME = "AI Gemini Bot"
    MAX_MESSAGE_LENGTH = 4096  # Максимальная длина сообщения в Telegram

def validate_config():
    """Проверяем, что все необходимые переменные установлены"""
    required_vars = ['TELEGRAM_TOKEN', 'API_KEY', 'ADMIN_IDS']
    missing_vars = [var for var in required_vars if not getattr(Config, var)]
    
    if missing_vars:
        raise ValueError(f"Отсутствуют обязательные переменные: {', '.join(missing_vars)}")
    
    print("✅ Конфигурация загружена успешно!")
    print(f"🤖 Бот: {Config.BOT_NAME}")
    print(f"👑 Админы: {Config.ADMIN_IDS}")