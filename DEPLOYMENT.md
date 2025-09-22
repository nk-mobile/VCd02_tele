# Руководство по развертыванию

Этот документ содержит подробные инструкции по развертыванию Telegram бота в различных средах.

## 🐳 Docker Hub

### Подготовка к публикации

1. **Создайте аккаунт на Docker Hub**
   - Перейдите на [hub.docker.com](https://hub.docker.com)
   - Зарегистрируйтесь или войдите в аккаунт

2. **Создайте репозиторий**
   - Нажмите "Create Repository"
   - Выберите имя репозитория (например, `telegram-bot`)
   - Установите видимость (Public/Private)

### Публикация образа

#### Автоматический способ
```bash
# Запустите скрипт сборки и отправки
./build-and-push.sh

# Или с указанием версии
./build-and-push.sh v1.0.0
```

#### Ручной способ
```bash
# 1. Войдите в Docker Hub
docker login

# 2. Соберите образ
docker build -t your-username/telegram-bot:latest .

# 3. Отправьте в Docker Hub
docker push your-username/telegram-bot:latest
```

### Использование опубликованного образа

```bash
# Запуск с переменными окружения
docker run -d \
  --name telegram-bot \
  -e TELEGRAM_BOT_TOKEN=your_token \
  -e OPENAI_API_KEY=your_key \
  your-username/telegram-bot:latest

# Или с файлом .env
docker run -d \
  --name telegram-bot \
  --env-file .env \
  your-username/telegram-bot:latest
```

## 🚀 VPS/Сервер

### Установка Docker на сервер

#### Ubuntu/Debian
```bash
# Обновление пакетов
sudo apt update

# Установка Docker
curl -fsSL https://get.docker.com -o get-docker.sh
sudo sh get-docker.sh

# Добавление пользователя в группу docker
sudo usermod -aG docker $USER

# Перезагрузка для применения изменений
sudo reboot
```

#### CentOS/RHEL
```bash
# Установка Docker
sudo yum install -y docker
sudo systemctl start docker
sudo systemctl enable docker
sudo usermod -aG docker $USER
```

### Развертывание на сервере

1. **Клонируйте репозиторий**
```bash
git clone <your-repo-url>
cd VCd02
```

2. **Создайте файл .env**
```bash
cp env_example.txt .env
nano .env  # Отредактируйте с вашими токенами
```

3. **Запустите с Docker Compose**
```bash
docker-compose up -d
```

4. **Проверьте статус**
```bash
docker-compose ps
docker-compose logs -f
```

## ☁️ Облачные платформы

### Heroku

1. **Создайте файл `Procfile`**
```
worker: python bot.py
```

2. **Создайте `runtime.txt`**
```
python-3.11.0
```

3. **Развертывание**
```bash
# Установите Heroku CLI
# Создайте приложение
heroku create your-bot-name

# Добавьте переменные окружения
heroku config:set TELEGRAM_BOT_TOKEN=your_token
heroku config:set OPENAI_API_KEY=your_key

# Разверните
git push heroku main
```

### Railway

1. **Подключите GitHub репозиторий**
2. **Добавьте переменные окружения в настройках**
3. **Railway автоматически развернет приложение**

### DigitalOcean App Platform

1. **Создайте новое приложение**
2. **Подключите GitHub репозиторий**
3. **Настройте переменные окружения**
4. **Выберите план и разверните**

## 🔧 Мониторинг и логи

### Просмотр логов
```bash
# Docker Compose
docker-compose logs -f

# Docker контейнер
docker logs -f telegram-bot

# Последние 100 строк
docker logs --tail 100 telegram-bot
```

### Мониторинг ресурсов
```bash
# Использование ресурсов контейнера
docker stats telegram-bot

# Информация о контейнере
docker inspect telegram-bot
```

### Автоматический перезапуск
```bash
# Docker Compose уже настроен на автоматический перезапуск
# Для обычного Docker контейнера:
docker run -d \
  --restart unless-stopped \
  --name telegram-bot \
  -e TELEGRAM_BOT_TOKEN=your_token \
  -e OPENAI_API_KEY=your_key \
  your-username/telegram-bot:latest
```

## 🔒 Безопасность

### Переменные окружения
- Никогда не коммитьте файл `.env` в Git
- Используйте сильные токены
- Регулярно обновляйте токены

### Сетевая безопасность
```bash
# Создайте изолированную сеть
docker network create bot-network

# Запустите контейнер в изолированной сети
docker run -d \
  --network bot-network \
  --name telegram-bot \
  -e TELEGRAM_BOT_TOKEN=your_token \
  -e OPENAI_API_KEY=your_key \
  your-username/telegram-bot:latest
```

## 📊 Масштабирование

### Горизонтальное масштабирование
```yaml
# docker-compose.yml
version: '3.8'
services:
  telegram-bot:
    image: your-username/telegram-bot:latest
    deploy:
      replicas: 3
    environment:
      - TELEGRAM_BOT_TOKEN=${TELEGRAM_BOT_TOKEN}
      - OPENAI_API_KEY=${OPENAI_API_KEY}
```

### Load Balancer
Для множественных экземпляров бота потребуется внешний load balancer, так как Telegram API не поддерживает горизонтальное масштабирование для одного бота.

## 🆘 Устранение неполадок

### Частые проблемы

1. **Бот не отвечает**
   - Проверьте токены в переменных окружения
   - Убедитесь, что контейнер запущен: `docker ps`
   - Проверьте логи: `docker logs telegram-bot`

2. **Ошибки OpenAI API**
   - Проверьте API ключ
   - Убедитесь в наличии средств на аккаунте OpenAI
   - Проверьте лимиты API

3. **Проблемы с сетью**
   - Убедитесь, что сервер имеет доступ к интернету
   - Проверьте настройки файрвола

### Полезные команды
```bash
# Перезапуск контейнера
docker restart telegram-bot

# Обновление образа
docker pull your-username/telegram-bot:latest
docker-compose up -d

# Очистка неиспользуемых образов
docker system prune -a
```
