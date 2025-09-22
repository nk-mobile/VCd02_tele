import os
import logging
import time
from dotenv import load_dotenv
from openai import OpenAI
import telebot
from telemetry import telemetry

# Загружаем переменные окружения
load_dotenv()

# Настройка логирования
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Получаем токены из переменных окружения
TELEGRAM_BOT_TOKEN = os.getenv('TELEGRAM_BOT_TOKEN')
OPENAI_API_KEY = os.getenv('OPENAI_API_KEY')
# OPENAI_BASE_URL = os.getenv('OPENAI_BASE_URL', 'https://openai.api.proxyapi.ru/v1')

# Проверяем наличие необходимых токенов
if not TELEGRAM_BOT_TOKEN:
    raise ValueError("TELEGRAM_BOT_TOKEN не найден в переменных окружения")
if not OPENAI_API_KEY:
    raise ValueError("OPENAI_API_KEY не найден в переменных окружения")

# Инициализируем OpenAI клиент
client = OpenAI(
    api_key=OPENAI_API_KEY,
    base_url="https://openai.api.proxyapi.ru/v1",
)

# Инициализируем Telegram бота
bot = telebot.TeleBot(TELEGRAM_BOT_TOKEN)

def get_chatgpt_response(user_message: str, user_id: int) -> str:
    """
    Отправляет сообщение пользователя в OpenAI ChatGPT и возвращает ответ
    
    Args:
        user_message (str): Сообщение от пользователя
        user_id (int): ID пользователя для телеметрии
        
    Returns:
        str: Ответ от ChatGPT
    """
    start_time = time.time()
    
    try:
        # Системное сообщение для задания роли боту
        system_message = "Ты вежливый и профессиональный личный помощник, работающий в Telegram."
        
        # Создаем запрос к ChatGPT
        chat_completion = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[
                {
                    "role": "system",
                    "content": system_message
                },
                {
                    "role": "user",
                    "content": user_message
                }
            ]
        )
        
        # Получаем ответ
        response = chat_completion.choices[0].message.content
        
        # Отслеживаем время ответа
        response_time = (time.time() - start_time) * 1000  # в миллисекундах
        telemetry.track_response_time(user_id, response_time, "chatgpt")
        
        return response
        
    except Exception as e:
        logger.error(f"Ошибка при обращении к OpenAI: {e}")
        
        # Отслеживаем ошибку
        telemetry.track_error(user_id, "openai_api_error", str(e), "chatgpt")
        
        return "Извините, произошла ошибка при обработке вашего запроса. Попробуйте позже."

@bot.message_handler(commands=['start'])
def send_welcome(message):
    """Обработчик команды /start"""
    user_id = message.from_user.id
    username = message.from_user.username
    
    # Отслеживаем активность пользователя
    telemetry.track_user_activity(user_id, username)
    telemetry.track_command_usage(user_id, 'start')
    
    welcome_text = (
        "👋 Здравствуйте! Я ваш персональный помощник-секретарь.\n\n"
        "Просто напишите мне сообщение, и я постараюсь помочь вам.\n"
        "Я вежливый и профессиональный, готов ответить на любые ваши вопросы!\n\n"
        "📊 Доступные команды:\n"
        "/help - справка\n"
        "/stats - статистика использования\n"
        "/analytics - аналитика бота"
    )
    bot.reply_to(message, welcome_text)

@bot.message_handler(commands=['help'])
def send_help(message):
    """Обработчик команды /help"""
    user_id = message.from_user.id
    
    # Отслеживаем использование команды
    telemetry.track_command_usage(user_id, 'help')
    
    help_text = (
        "🤖 Как я могу помочь:\n\n"
        "• Просто напишите мне любое сообщение\n"
        "• Я отвечу вежливо и профессионально\n"
        "• Использую ChatGPT для генерации ответов\n\n"
        "📋 Команды:\n"
        "/start - приветствие\n"
        "/help - эта справка\n"
        "/stats - статистика использования\n"
        "/analytics - аналитика бота\n"
        "/settings - настройки"
    )
    bot.reply_to(message, help_text)

@bot.message_handler(func=lambda message: True)
def handle_text_message(message):
    """Обработчик всех текстовых сообщений"""
    user_id = message.from_user.id
    username = message.from_user.username
    
    try:
        # Отслеживаем активность пользователя
        telemetry.track_user_activity(user_id, username)
        
        # Показываем, что бот печатает
        bot.send_chat_action(message.chat.id, 'typing')
        
        # Получаем ответ от ChatGPT
        response = get_chatgpt_response(message.text, user_id)
        
        # Отправляем ответ пользователю
        bot.reply_to(message, response)
        
        logger.info(f"Обработано сообщение от пользователя {user_id}")
        
    except Exception as e:
        logger.error(f"Ошибка при обработке сообщения: {e}")
        telemetry.track_error(user_id, "message_processing_error", str(e))
        bot.reply_to(message, "Произошла ошибка при обработке вашего сообщения. Попробуйте позже.")

@bot.message_handler(commands=['stats'])
def send_stats(message):
    """Обработчик команды /stats - показывает статистику пользователя"""
    user_id = message.from_user.id
    
    # Отслеживаем использование команды
    telemetry.track_command_usage(user_id, 'stats')
    
    try:
        # Получаем метрики вовлеченности
        engagement_metrics = telemetry.get_user_engagement_metrics()
        
        stats_text = (
            "📊 <b>Статистика бота</b>\n\n"
            f"👥 Всего пользователей: {engagement_metrics['total_users']}\n"
            f"📅 Активных сегодня: {engagement_metrics['daily_active_users']}\n"
            f"📆 Активных за неделю: {engagement_metrics['weekly_active_users']}\n"
            f"💬 Среднее сообщений на пользователя: {engagement_metrics['average_messages_per_user']:.1f}\n"
            f"⚡ Среднее время ответа: {telemetry.get_average_response_time():.0f} мс\n\n"
            f"🕐 Время: {time.strftime('%H:%M:%S')}"
        )
        
        bot.reply_to(message, stats_text, parse_mode='HTML')
        
    except Exception as e:
        logger.error(f"Ошибка при получении статистики: {e}")
        telemetry.track_error(user_id, "stats_error", str(e), "stats")
        bot.reply_to(message, "Ошибка при получении статистики. Попробуйте позже.")

@bot.message_handler(commands=['analytics'])
def send_analytics(message):
    """Обработчик команды /analytics - показывает детальную аналитику"""
    user_id = message.from_user.id
    
    # Отслеживаем использование команды
    telemetry.track_command_usage(user_id, 'analytics')
    
    try:
        # Получаем статистику команд
        command_stats = telemetry.get_command_stats()
        error_stats = telemetry.get_error_stats()
        drop_off_stats = telemetry.get_drop_off_stats()
        
        # Формируем текст аналитики
        analytics_text = "📈 <b>Детальная аналитика</b>\n\n"
        
        # Статистика команд
        analytics_text += "🎯 <b>Использование команд:</b>\n"
        for command, count in sorted(command_stats.items(), key=lambda x: x[1], reverse=True)[:5]:
            analytics_text += f"• /{command}: {count}\n"
        
        # Статистика ошибок
        if error_stats:
            analytics_text += "\n❌ <b>Ошибки:</b>\n"
            for error_type, count in sorted(error_stats.items(), key=lambda x: x[1], reverse=True)[:3]:
                analytics_text += f"• {error_type}: {count}\n"
        
        # Точки отказа
        if drop_off_stats:
            analytics_text += "\n🚫 <b>Точки отказа:</b>\n"
            for point, count in sorted(drop_off_stats.items(), key=lambda x: x[1], reverse=True)[:3]:
                analytics_text += f"• {point}: {count}\n"
        
        analytics_text += f"\n🕐 Обновлено: {time.strftime('%H:%M:%S')}"
        
        bot.reply_to(message, analytics_text, parse_mode='HTML')
        
    except Exception as e:
        logger.error(f"Ошибка при получении аналитики: {e}")
        telemetry.track_error(user_id, "analytics_error", str(e), "analytics")
        bot.reply_to(message, "Ошибка при получении аналитики. Попробуйте позже.")

@bot.message_handler(commands=['settings'])
def send_settings(message):
    """Обработчик команды /settings - настройки бота"""
    user_id = message.from_user.id
    
    # Отслеживаем использование команды
    telemetry.track_command_usage(user_id, 'settings')
    
    settings_text = (
        "⚙️ <b>Настройки бота</b>\n\n"
        "🔔 <b>Уведомления:</b>\n"
        "• Мониторинг памяти сервера каждые 3 минуты\n"
        "• Уведомления при критическом уровне памяти\n\n"
        "📊 <b>Аналитика:</b>\n"
        "• Сбор метрик использования\n"
        "• Отслеживание производительности\n"
        "• Анализ поведения пользователей\n\n"
        "🛡️ <b>Безопасность:</b>\n"
        "• Все данные анонимизированы\n"
        "• Токены защищены\n"
        "• Логирование для отладки\n\n"
        "Используйте /help для списка команд"
    )
    
    bot.reply_to(message, settings_text, parse_mode='HTML')

def main():
    """Основная функция запуска бота"""
    logger.info("Запуск Telegram-бота...")
    
    try:
        # Запускаем бота
        logger.info("Бот запущен и ожидает сообщения...")
        bot.polling(none_stop=True, interval=0)
        
    except KeyboardInterrupt:
        logger.info("Бот остановлен пользователем")
    except Exception as e:
        logger.error(f"Ошибка при запуске бота: {e}")

if __name__ == "__main__":
    main()
