import requests
import asyncio
import signal
import sys
from telegram import Update
from telegram.ext import Application, CommandHandler, MessageHandler, filters, ContextTypes
from telegram.constants import ChatAction

from config import Config, validate_config

class GeminiBot:
    def __init__(self):
        self.url = Config.GEMINI_URL
        self.headers = {
            'Content-Type': 'application/json',
            'X-goog-api-key': Config.API_KEY
        }
    
    def ask(self, question):
        """Отправляет запрос к Gemini API"""
        data = {
            "contents": [{
                "parts": [{"text": question}]
            }]
        }
        
        try:
            response = requests.post(self.url, json=data, headers=self.headers, timeout=30)
            
            if response.status_code == 200:
                result = response.json()
                return result['candidates'][0]['content']['parts'][0]['text']
            else:
                error_msg = f"Ошибка API ({response.status_code}): {response.text[:100]}..."
                print(error_msg)
                return "Извините, произошла ошибка при обработке запроса"
                
        except requests.exceptions.Timeout:
            return "Извините, время ожидания ответа истекло"
        except Exception as e:
            print(f"Ошибка соединения: {e}")
            return "Извините, произошла ошибка соединения"

# Создаем экземпляр бота
gemini_bot = GeminiBot()

# Глобальная переменная для управления приложением
app = None

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Обработчик команды /start"""
    user = update.effective_user
    welcome_text = (
        f"Привет, {user.first_name}! 👋\n"
        f"Я {Config.BOT_NAME} на основе Google Gemini.\n"
        "Просто напишите мне вопрос, и я постараюсь помочь!"
    )
    await update.message.reply_text(welcome_text)

async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Обработчик текстовых сообщений"""
    user_message = update.message.text
    
    # Показываем статус "печатает..."
    await context.bot.send_chat_action(
        chat_id=update.effective_chat.id, 
        action=ChatAction.TYPING
    )
    
    # Получаем ответ от ИИ
    ai_response = gemini_bot.ask(user_message)
    
    # Разбиваем длинные сообщения на части (ограничение Telegram)
    if len(ai_response) > Config.MAX_MESSAGE_LENGTH:
        for i in range(0, len(ai_response), Config.MAX_MESSAGE_LENGTH):
            await update.message.reply_text(ai_response[i:i + Config.MAX_MESSAGE_LENGTH])
            await asyncio.sleep(0.5)
    else:
        await update.message.reply_text(ai_response)

async def admin_stats(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Команда для админов (/stats)"""
    user_id = update.effective_user.id
    
    if user_id in Config.ADMIN_IDS:
        stats_text = (
            f"🤖 Статистика {Config.BOT_NAME}\n"
            f"👑 Админ: {update.effective_user.first_name}\n"
            f"🆔 ID: {user_id}\n"
            f"✅ Бот работает нормально"
        )
        await update.message.reply_text(stats_text)
    else:
        await update.message.reply_text("У вас нет прав для этой команды")

async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Команда /help"""
    help_text = (
        "🤖 Доступные команды:\n"
        "/start - начать общение\n"
        "/help - показать эту справку\n"
        "/stats - статистика (только для админов)\n\n"
        "Просто напишите любой вопрос, и я отвечу!"
    )
    await update.message.reply_text(help_text)

async def stop_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Команда /stop для админов (остановка бота)"""
    user_id = update.effective_user.id
    
    if user_id in Config.ADMIN_IDS:
        await update.message.reply_text("🛑 Останавливаю бота...")
        print("Остановка по команде администратора...")
        sys.exit(0)
    else:
        await update.message.reply_text("У вас нет прав для этой команды")

async def error_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Обработчик ошибок"""
    error = context.error
    
    # Игнорируем ошибку конфликта (уже обрабатывается)
    if "terminated by other getUpdates request" in str(error):
        return
        
    print(f"Ошибка: {error}")
    
    if update and update.effective_message:
        try:
            await update.effective_message.reply_text(
                "⚠️ Произошла ошибка. Попробуйте позже."
            )
        except:
            pass

def signal_handler(sig, frame):
    """Обработчик сигналов завершения"""
    print(f"\n🛑 Получен сигнал {sig}. Останавливаю бота...")
    if app:
        print("Останавливаю приложение...")
        app.stop()
    sys.exit(0)

def main():
    """Основная функция запуска бота"""
    global app
    
    try:
        # Проверяем конфигурацию
        validate_config()
        
        # Регистрируем обработчики сигналов
        signal.signal(signal.SIGINT, signal_handler)
        signal.signal(signal.SIGTERM, signal_handler)
        
        # Создаем приложение с настройками для избежания конфликтов
        app = Application.builder().token(Config.TELEGRAM_TOKEN).build()
        
        # Добавляем обработчики
        app.add_handler(CommandHandler("start", start))
        app.add_handler(CommandHandler("help", help_command))
        app.add_handler(CommandHandler("stats", admin_stats))
        app.add_handler(CommandHandler("stop", stop_command))
        app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))
        
        # Обработчик ошибок
        app.add_error_handler(error_handler)
        
        # Запускаем бота
        print(f"🚀 {Config.BOT_NAME} запущен...")
        print("📍 Бот ID:", Config.TELEGRAM_TOKEN.split(':')[0])
        print("👑 Админы:", Config.ADMIN_IDS)
        print("⏹️  Для остановки нажмите Ctrl+C или отправьте /stop администратору")
        print("-" * 50)
        
        # Запускаем опрос с обработкой конфликтов
        app.run_polling(
            poll_interval=1.0,
            timeout=20,
            drop_pending_updates=True  # Важно! Игнорируем старые сообщения
        )
        
    except KeyboardInterrupt:
        print("\n🛑 Остановлено пользователем")
    except Exception as e:
        print(f"❌ Критическая ошибка при запуске: {e}")
        print("🔧 Проверьте:")
        print("   - Завершены ли предыдущие процессы бота")
        print("   - Корректность токена в .env файле")
        print("   - Интернет-соединение")

if __name__ == "__main__":
    main()