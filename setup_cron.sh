#!/bin/bash

# Скрипт для настройки Cron задачи мониторинга памяти
# Использование: ./setup_cron.sh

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

# Проверяем, что скрипт запущен от root или с sudo
if [ "$EUID" -ne 0 ]; then
    error "Этот скрипт должен быть запущен с правами root или через sudo"
    exit 1
fi

# Получаем путь к проекту
PROJECT_DIR=$(pwd)
PYTHON_PATH=$(which python3)
MEMORY_SCRIPT="$PROJECT_DIR/memory_monitor.py"

log "Настройка Cron для мониторинга памяти..."

# Проверяем наличие Python и необходимых модулей
info "Проверка зависимостей..."
if ! command -v python3 &> /dev/null; then
    error "Python3 не найден. Установите Python3 и попробуйте снова."
    exit 1
fi

# Проверяем наличие psutil
if ! python3 -c "import psutil" 2>/dev/null; then
    warn "psutil не найден. Устанавливаем..."
    pip3 install psutil
fi

# Проверяем наличие requests
if ! python3 -c "import requests" 2>/dev/null; then
    warn "requests не найден. Устанавливаем..."
    pip3 install requests
fi

# Проверяем наличие скрипта мониторинга
if [ ! -f "$MEMORY_SCRIPT" ]; then
    error "Скрипт мониторинга памяти не найден: $MEMORY_SCRIPT"
    exit 1
fi

# Делаем скрипт исполняемым
chmod +x "$MEMORY_SCRIPT"

# Создаем директорию для логов
LOG_DIR="/var/log/memory-monitor"
mkdir -p "$LOG_DIR"
chmod 755 "$LOG_DIR"

# Создаем файл конфигурации для переменных окружения
ENV_FILE="/etc/memory-monitor.env"
if [ ! -f "$ENV_FILE" ]; then
    info "Создание файла конфигурации: $ENV_FILE"
    cat > "$ENV_FILE" << EOF
# Конфигурация мониторинга памяти
# Отредактируйте эти значения под ваши настройки

# Telegram Bot Token (обязательно)
TELEGRAM_BOT_TOKEN=your_telegram_bot_token_here

# ID чата для уведомлений (обязательно)
# Получить можно отправив сообщение боту @userinfobot
TELEGRAM_CHAT_ID=your_chat_id_here

# Better Stack (опционально)
BETTER_STACK_TOKEN=your_better_stack_token_here
BETTER_STACK_SOURCE=your_better_stack_source_here
EOF
    chmod 600 "$ENV_FILE"
    warn "Файл конфигурации создан: $ENV_FILE"
    warn "Отредактируйте файл и добавьте ваши токены!"
fi

# Создаем Cron задачу
CRON_JOB="*/3 * * * * cd $PROJECT_DIR && /usr/bin/env -i $(cat $ENV_FILE | xargs) $PYTHON_PATH $MEMORY_SCRIPT >> $LOG_DIR/memory-monitor.log 2>&1"

# Проверяем, существует ли уже такая задача
if crontab -l 2>/dev/null | grep -q "memory_monitor.py"; then
    warn "Cron задача для мониторинга памяти уже существует"
    info "Текущие задачи:"
    crontab -l | grep "memory_monitor.py"
    
    read -p "Хотите заменить существующую задачу? (y/N): " -n 1 -r
    echo
    if [[ $REPLY =~ ^[Yy]$ ]]; then
        # Удаляем старую задачу
        crontab -l | grep -v "memory_monitor.py" | crontab -
        log "Старая задача удалена"
    else
        info "Задача не изменена"
        exit 0
    fi
fi

# Добавляем новую задачу
(crontab -l 2>/dev/null; echo "$CRON_JOB") | crontab -

log "Cron задача добавлена успешно!"
info "Задача будет выполняться каждые 3 минуты"
info "Логи будут сохраняться в: $LOG_DIR/memory-monitor.log"

# Создаем скрипт для управления мониторингом
MANAGE_SCRIPT="/usr/local/bin/memory-monitor"
cat > "$MANAGE_SCRIPT" << 'EOF'
#!/bin/bash

case "$1" in
    start)
        echo "Мониторинг памяти уже настроен через Cron"
        echo "Проверьте статус: crontab -l | grep memory_monitor"
        ;;
    stop)
        echo "Удаление задачи мониторинга памяти..."
        crontab -l | grep -v "memory_monitor.py" | crontab -
        echo "Задача удалена"
        ;;
    status)
        echo "Статус мониторинга памяти:"
        if crontab -l 2>/dev/null | grep -q "memory_monitor.py"; then
            echo "✅ Активен"
            crontab -l | grep "memory_monitor.py"
        else
            echo "❌ Неактивен"
        fi
        ;;
    logs)
        echo "Последние 50 строк логов:"
        tail -n 50 /var/log/memory-monitor/memory-monitor.log
        ;;
    test)
        echo "Тестовый запуск мониторинга памяти..."
        cd /media/myhdd/cursor/VCd02
        /usr/bin/env -i $(cat /etc/memory-monitor.env | xargs) python3 memory_monitor.py
        ;;
    *)
        echo "Использование: $0 {start|stop|status|logs|test}"
        echo "  start  - показать информацию о запуске"
        echo "  stop   - остановить мониторинг"
        echo "  status - показать статус"
        echo "  logs   - показать логи"
        echo "  test   - тестовый запуск"
        exit 1
        ;;
esac
EOF

chmod +x "$MANAGE_SCRIPT"

log "Создан скрипт управления: $MANAGE_SCRIPT"
info "Использование:"
info "  memory-monitor status  - проверить статус"
info "  memory-monitor logs    - посмотреть логи"
info "  memory-monitor test    - тестовый запуск"
info "  memory-monitor stop    - остановить мониторинг"

# Показываем текущие задачи
info "Текущие Cron задачи:"
crontab -l

log "Настройка завершена!"
warn "Не забудьте отредактировать файл конфигурации: $ENV_FILE"
