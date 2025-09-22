#!/bin/bash

# Скрипт для сборки и отправки Docker образа в Docker Hub
# Использование: ./build-and-push.sh [tag]

set -e

# Цвета для вывода
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Функция для вывода сообщений
log() {
    echo -e "${GREEN}[INFO]${NC} $1"
}

warn() {
    echo -e "${YELLOW}[WARN]${NC} $1"
}

error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

# Проверяем, что Docker запущен
if ! docker info > /dev/null 2>&1; then
    error "Docker не запущен. Пожалуйста, запустите Docker и попробуйте снова."
    exit 1
fi

# Получаем имя пользователя Docker Hub
if [ -z "$DOCKER_USERNAME" ]; then
    read -p "Введите ваше имя пользователя Docker Hub: " DOCKER_USERNAME
fi

# Имя образа
IMAGE_NAME="telegram-bot"
FULL_IMAGE_NAME="$DOCKER_USERNAME/$IMAGE_NAME"

# Тег (по умолчанию latest)
TAG=${1:-latest}

log "Сборка Docker образа: $FULL_IMAGE_NAME:$TAG"

# Сборка образа
docker build -t "$FULL_IMAGE_NAME:$TAG" .

if [ $? -eq 0 ]; then
    log "Образ успешно собран!"
else
    error "Ошибка при сборке образа"
    exit 1
fi

# Создаем тег latest если указан другой тег
if [ "$TAG" != "latest" ]; then
    log "Создание тега latest..."
    docker tag "$FULL_IMAGE_NAME:$TAG" "$FULL_IMAGE_NAME:latest"
fi

# Вход в Docker Hub
log "Вход в Docker Hub..."
docker login

if [ $? -eq 0 ]; then
    log "Успешный вход в Docker Hub!"
else
    error "Ошибка входа в Docker Hub"
    exit 1
fi

# Отправка образа
log "Отправка образа в Docker Hub..."
docker push "$FULL_IMAGE_NAME:$TAG"

if [ $? -eq 0 ]; then
    log "Образ $FULL_IMAGE_NAME:$TAG успешно отправлен в Docker Hub!"
else
    error "Ошибка при отправке образа"
    exit 1
fi

# Отправка тега latest если он был создан
if [ "$TAG" != "latest" ]; then
    log "Отправка тега latest..."
    docker push "$FULL_IMAGE_NAME:latest"
    
    if [ $? -eq 0 ]; then
        log "Тег latest успешно отправлен!"
    else
        warn "Ошибка при отправке тега latest"
    fi
fi

log "Готово! Ваш образ доступен по адресу: https://hub.docker.com/r/$DOCKER_USERNAME/$IMAGE_NAME"
log "Для запуска используйте: docker run -e TELEGRAM_BOT_TOKEN=your_token -e OPENAI_API_KEY=your_key $FULL_IMAGE_NAME:$TAG"
