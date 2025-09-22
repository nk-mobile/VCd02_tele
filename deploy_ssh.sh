#!/bin/bash

# Скрипт для развертывания бота на удаленный сервер через SSH
# Использование: ./deploy_ssh.sh [server] [username]

set -e

# Цвета для вывода
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Функции для вывода сообщений
log() {
    echo -e "${GREEN}[INFO]${NC} $1"
}

warn() {
    echo -e "${YELLOW}[WARN]${NC} $1"
}

error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

info() {
    echo -e "${BLUE}[INFO]${NC} $1"
}

# Параметры
SERVER=${1:-"cloud"}
USERNAME=${2:-"root"}
REMOTE_DIR="/opt/telegram-bot"
DOCKER_IMAGE="nkoul151/nkoul_proxyapi_bot"

log "Развертывание Telegram бота на сервер $SERVER..."

# Проверяем подключение к серверу
info "Проверка подключения к серверу..."
if ! ssh -o ConnectTimeout=10 -o BatchMode=yes $USERNAME@$SERVER exit 2>/dev/null; then
    error "Не удается подключиться к серверу $SERVER"
    error "Убедитесь, что:"
    error "1. SSH ключи настроены"
    error "2. Сервер доступен"
    error "3. Пользователь $USERNAME существует"
    exit 1
fi

log "Подключение к серверу установлено"

# Создаем директорию на сервере
info "Создание рабочей директории на сервере..."
ssh $USERNAME@$SERVER "mkdir -p $REMOTE_DIR"

# Копируем файлы на сервер
info "Копирование файлов на сервер..."
scp -r . $USERNAME@$SERVER:$REMOTE_DIR/

# Выполняем настройку на сервере
info "Настройка на сервере..."
ssh $USERNAME@$SERVER << EOF
    cd $REMOTE_DIR
    
    # Обновляем систему
    echo "Обновление системы..."
    apt update && apt upgrade -y
    
    # Устанавливаем Docker если не установлен
    if ! command -v docker &> /dev/null; then
        echo "Установка Docker..."
        curl -fsSL https://get.docker.com -o get-docker.sh
        sh get-docker.sh
        systemctl start docker
        systemctl enable docker
    fi
    
    # Устанавливаем Docker Compose если не установлен
    if ! command -v docker-compose &> /dev/null; then
        echo "Установка Docker Compose..."
        curl -L "https://github.com/docker/compose/releases/latest/download/docker-compose-\$(uname -s)-\$(uname -m)" -o /usr/local/bin/docker-compose
        chmod +x /usr/local/bin/docker-compose
    fi
    
    # Создаем файл .env если не существует
    if [ ! -f .env ]; then
        echo "Создание файла .env..."
        cp env_example.txt .env
        echo "⚠️  ВАЖНО: Отредактируйте файл .env и добавьте ваши токены!"
    fi
    
    # Создаем директорию для логов
    mkdir -p /var/log/memory-monitor
    chmod 755 /var/log/memory-monitor
    
    # Делаем скрипты исполняемыми
    chmod +x *.sh
    
    echo "Настройка завершена"
EOF

# Создаем systemd сервис для бота
info "Создание systemd сервиса..."
ssh $USERNAME@$SERVER << EOF
    cat > /etc/systemd/system/telegram-bot.service << 'SERVICE_EOF'
[Unit]
Description=Telegram Bot with Memory Monitoring
After=docker.service
Requires=docker.service

[Service]
Type=oneshot
RemainAfterExit=yes
WorkingDirectory=$REMOTE_DIR
ExecStart=/usr/bin/docker-compose up -d
ExecStop=/usr/bin/docker-compose down
TimeoutStartSec=0

[Install]
WantedBy=multi-user.target
SERVICE_EOF

    # Перезагружаем systemd
    systemctl daemon-reload
    systemctl enable telegram-bot.service
    
    echo "Systemd сервис создан и включен"
EOF

# Настраиваем Cron для мониторинга памяти
info "Настройка мониторинга памяти..."
ssh $USERNAME@$SERVER << EOF
    # Устанавливаем Python зависимости для мониторинга
    apt install -y python3 python3-pip
    pip3 install psutil requests
    
    # Настраиваем Cron
    ./setup_cron.sh
EOF

# Создаем скрипт управления
info "Создание скрипта управления..."
ssh $USERNAME@$SERVER << EOF
    cat > /usr/local/bin/telegram-bot-manage << 'MANAGE_EOF'
#!/bin/bash

case "\$1" in
    start)
        echo "Запуск Telegram бота..."
        systemctl start telegram-bot
        echo "Бот запущен"
        ;;
    stop)
        echo "Остановка Telegram бота..."
        systemctl stop telegram-bot
        echo "Бот остановлен"
        ;;
    restart)
        echo "Перезапуск Telegram бота..."
        systemctl restart telegram-bot
        echo "Бот перезапущен"
        ;;
    status)
        echo "Статус Telegram бота:"
        systemctl status telegram-bot --no-pager
        echo ""
        echo "Статус мониторинга памяти:"
        memory-monitor status
        ;;
    logs)
        echo "Логи Telegram бота:"
        docker-compose -f $REMOTE_DIR/docker-compose.yml logs -f --tail=50
        ;;
    update)
        echo "Обновление бота..."
        cd $REMOTE_DIR
        docker-compose pull
        docker-compose up -d
        echo "Бот обновлен"
        ;;
    memory-logs)
        echo "Логи мониторинга памяти:"
        memory-monitor logs
        ;;
    *)
        echo "Использование: \$0 {start|stop|restart|status|logs|update|memory-logs}"
        echo "  start        - запустить бота"
        echo "  stop         - остановить бота"
        echo "  restart      - перезапустить бота"
        echo "  status       - показать статус"
        echo "  logs         - показать логи бота"
        echo "  update       - обновить бота"
        echo "  memory-logs  - показать логи мониторинга памяти"
        exit 1
        ;;
esac
MANAGE_EOF

    chmod +x /usr/local/bin/telegram-bot-manage
    echo "Скрипт управления создан: telegram-bot-manage"
EOF

# Создаем скрипт для загрузки приватного образа
info "Создание скрипта загрузки приватного образа..."
ssh $USERNAME@$SERVER << EOF
    cat > $REMOTE_DIR/load_private_image.sh << 'LOAD_EOF'
#!/bin/bash

# Скрипт для загрузки приватного образа из Docker Hub
# Использование: ./load_private_image.sh

echo "Загрузка приватного образа $DOCKER_IMAGE..."

# Входим в Docker Hub
echo "Вход в Docker Hub..."
docker login

# Загружаем образ
echo "Загрузка образа..."
docker pull $DOCKER_IMAGE

# Обновляем docker-compose.yml для использования приватного образа
echo "Обновление docker-compose.yml..."
cat > docker-compose.yml << 'COMPOSE_EOF'
version: '3.8'

services:
  telegram-bot:
    image: $DOCKER_IMAGE
    container_name: telegram-bot
    restart: unless-stopped
    environment:
      - TELEGRAM_BOT_TOKEN=\${TELEGRAM_BOT_TOKEN}
      - OPENAI_API_KEY=\${OPENAI_API_KEY}
      - OPENAI_BASE_URL=\${OPENAI_BASE_URL:-https://openai.api.proxyapi.ru/v1}
      - BETTER_STACK_TOKEN=\${BETTER_STACK_TOKEN}
      - BETTER_STACK_SOURCE=\${BETTER_STACK_SOURCE}
      - TELEGRAM_CHAT_ID=\${TELEGRAM_CHAT_ID}
    env_file:
      - .env
    volumes:
      - ./logs:/app/logs
    networks:
      - bot-network

networks:
  bot-network:
    driver: bridge
COMPOSE_EOF

echo "Образ загружен и настроен!"
echo "Теперь можно запустить бота: telegram-bot-manage start"
LOAD_EOF

    chmod +x $REMOTE_DIR/load_private_image.sh
    echo "Скрипт загрузки создан"
EOF

# Показываем итоговую информацию
log "Развертывание завершено!"
info "Следующие шаги:"
info "1. Подключитесь к серверу: ssh $USERNAME@$SERVER"
info "2. Перейдите в директорию: cd $REMOTE_DIR"
info "3. Отредактируйте .env файл с вашими токенами"
info "4. Загрузите приватный образ: ./load_private_image.sh"
info "5. Запустите бота: telegram-bot-manage start"

info "Полезные команды:"
info "  telegram-bot-manage status  - статус бота"
info "  telegram-bot-manage logs    - логи бота"
info "  memory-monitor status       - статус мониторинга памяти"
info "  memory-monitor logs         - логи мониторинга памяти"

log "Готово! 🚀"
