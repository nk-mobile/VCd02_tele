# Telegram Bot - Персональный Помощник

Этот проект представляет собой Telegram-бота, который работает как персональный помощник-секретарь, используя OpenAI ChatGPT для генерации ответов.

## Возможности

- 🤖 Вежливое и профессиональное общение
- 💬 Обработка текстовых сообщений
- 🧠 Интеграция с OpenAI ChatGPT
- 🔒 Безопасное хранение токенов в переменных окружения
- 📝 Логирование всех операций
- 📊 **Мониторинг памяти сервера** с уведомлениями в Telegram
- 📈 **Детальная аналитика** использования бота
- ⚡ **Мониторинг производительности** (время ответа, ошибки)
- 👥 **UX-метрики** (активные пользователи, глубина взаимодействия)
- 🔔 **Автоматические уведомления** о состоянии сервера

## Установка

1. Клонируйте репозиторий:
```bash
git clone <your-repo-url>
cd VCb01
```

2. Установите зависимости:
```bash
pip install -r requirements.txt
```

3. Создайте файл `.env` на основе `env_example.txt`:
```bash
cp env_example.txt .env
```

4. Отредактируйте файл `.env` и добавьте ваши токены:
```env
TELEGRAM_BOT_TOKEN=your_telegram_bot_token_here
OPENAI_API_KEY=your_openai_api_key_here
OPENAI_BASE_URL=https://openai.api.proxyapi.ru/v1
```

## Получение токенов

### Telegram Bot Token
1. Найдите @BotFather в Telegram
2. Отправьте команду `/newbot`
3. Следуйте инструкциям для создания бота
4. Скопируйте полученный токен

### OpenAI API Key
1. Зарегистрируйтесь на [OpenAI](https://openai.com/)
2. Перейдите в раздел API Keys
3. Создайте новый API ключ
4. Скопируйте ключ

## Запуск

### Обычный запуск
```bash
python bot.py
```

### Запуск с Docker

#### Сборка и запуск локально
```bash
# Сборка образа
docker build -t telegram-bot .

# Запуск контейнера
docker run -e TELEGRAM_BOT_TOKEN=your_token -e OPENAI_API_KEY=your_key telegram-bot
```

#### Использование Docker Compose
```bash
# Создайте файл .env на основе env_example.txt
cp env_example.txt .env

# Отредактируйте .env файл с вашими токенами
# Затем запустите:
docker-compose up -d
```

#### Запуск из Docker Hub
```bash
# Замените your-username на ваше имя пользователя Docker Hub
docker run -e TELEGRAM_BOT_TOKEN=your_token -e OPENAI_API_KEY=your_key your-username/telegram-bot:latest
```

## Использование

1. Найдите вашего бота в Telegram по имени
2. Отправьте команду `/start` для начала работы
3. Напишите любое сообщение - бот ответит вежливо и профессионально
4. Используйте `/help` для получения справки

### 📊 Команды аналитики

- `/stats` - показывает общую статистику бота
- `/analytics` - детальная аналитика использования
- `/settings` - настройки и информация о боте

### 🔔 Мониторинг памяти

Бот автоматически отслеживает состояние памяти сервера каждые 3 минуты и отправляет уведомления при:
- Использовании памяти > 85%
- Свободной памяти < 1 ГБ
- Критическом уровне памяти > 95%

## Публикация в Docker Hub

### Автоматическая сборка и отправка
```bash
# Сделайте скрипт исполняемым (если еще не сделано)
chmod +x build-and-push.sh

# Запустите скрипт
./build-and-push.sh

# Или с указанием тега
./build-and-push.sh v1.0.0
```

### Ручная сборка и отправка
```bash
# 1. Войдите в Docker Hub
docker login

# 2. Соберите образ
docker build -t your-username/telegram-bot:latest .

# 3. Отправьте в Docker Hub
docker push your-username/telegram-bot:latest
```

## 🚀 Развертывание на удаленный сервер

### Автоматическое развертывание через SSH
```bash
# Развертывание на сервер "cloud" под пользователем "root"
./deploy_ssh.sh cloud root

# Или на другой сервер
./deploy_ssh.sh your-server.com your-username
```

### Ручное развертывание
```bash
# 1. Подключитесь к серверу
ssh user@server

# 2. Клонируйте репозиторий
git clone <your-repo-url>
cd VCd02

# 3. Настройте переменные окружения
cp env_example.txt .env
nano .env  # Отредактируйте с вашими токенами

# 4. Загрузите приватный образ
./load_private_image.sh

# 5. Запустите бота
telegram-bot-manage start
```

### Управление ботом на сервере
```bash
telegram-bot-manage start      # Запустить бота
telegram-bot-manage stop       # Остановить бота
telegram-bot-manage restart    # Перезапустить бота
telegram-bot-manage status     # Статус бота
telegram-bot-manage logs       # Логи бота
telegram-bot-manage update     # Обновить бота
```

### Мониторинг памяти
```bash
memory-monitor status          # Статус мониторинга
memory-monitor logs           # Логи мониторинга
memory-monitor test           # Тестовый запуск
```

## Структура проекта

```
VCd02/
├── bot.py                    # Основной файл бота
├── telemetry.py              # Модуль телеметрии и аналитики
├── memory_monitor.py         # Скрипт мониторинга памяти
├── requirements.txt          # Зависимости Python
├── env_example.txt          # Пример файла с переменными окружения
├── Dockerfile               # Docker конфигурация
├── docker-compose.yml       # Docker Compose конфигурация
├── .dockerignore            # Исключения для Docker
├── build-and-push.sh        # Скрипт для сборки и отправки в Docker Hub
├── deploy_ssh.sh            # Скрипт развертывания на удаленный сервер
├── setup_cron.sh            # Скрипт настройки мониторинга памяти
├── DEPLOYMENT.md            # Подробное руководство по развертыванию
└── README.md                # Этот файл
```

## Особенности реализации

- **Системное сообщение**: Каждый запрос к ChatGPT включает системное сообщение для задания роли бота
- **Обработка ошибок**: Комплексная обработка ошибок с логированием
- **Логирование**: Подробное логирование всех операций
- **Безопасность**: Токены хранятся только в переменных окружения
- **Готовность к запуску**: Код готов к запуску без дополнительных настроек

## Требования

### Для обычного запуска
- Python 3.7+
- PyTelegramBotAPI
- OpenAI Python client
- python-dotenv

### Для Docker
- Docker
- Docker Compose (опционально)

## Лицензия

MIT License
