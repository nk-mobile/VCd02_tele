#!/usr/bin/env python3
"""
Скрипт мониторинга памяти сервера
Отправляет уведомления в Telegram при низком количестве свободной памяти
"""

import os
import sys
import psutil
import requests
import json
from datetime import datetime
from typing import Dict, List, Optional

# Настройки
MEMORY_THRESHOLD_PERCENT = 85  # Порог использования памяти в процентах
MEMORY_THRESHOLD_GB = 1.0      # Минимальное количество свободной памяти в ГБ

class MemoryMonitor:
    def __init__(self):
        self.telegram_token = os.getenv('TELEGRAM_BOT_TOKEN')
        self.chat_id = os.getenv('TELEGRAM_CHAT_ID')  # ID чата для уведомлений
        self.better_stack_token = os.getenv('BETTER_STACK_TOKEN')
        self.better_stack_source = os.getenv('BETTER_STACK_SOURCE')
        
        if not self.telegram_token:
            raise ValueError("TELEGRAM_BOT_TOKEN не найден в переменных окружения")
        if not self.chat_id:
            raise ValueError("TELEGRAM_CHAT_ID не найден в переменных окружения")
    
    def get_memory_info(self) -> Dict:
        """Получает информацию о памяти системы"""
        memory = psutil.virtual_memory()
        swap = psutil.swap_memory()
        
        return {
            'total_gb': round(memory.total / (1024**3), 2),
            'available_gb': round(memory.available / (1024**3), 2),
            'used_gb': round(memory.used / (1024**3), 2),
            'percent_used': memory.percent,
            'swap_total_gb': round(swap.total / (1024**3), 2),
            'swap_used_gb': round(swap.used / (1024**3), 2),
            'swap_percent': swap.percent
        }
    
    def get_disk_info(self) -> Dict:
        """Получает информацию о дисковом пространстве"""
        disk = psutil.disk_usage('/')
        return {
            'total_gb': round(disk.total / (1024**3), 2),
            'free_gb': round(disk.free / (1024**3), 2),
            'used_gb': round(disk.used / (1024**3), 2),
            'percent_used': round((disk.used / disk.total) * 100, 2)
        }
    
    def get_cpu_info(self) -> Dict:
        """Получает информацию о CPU"""
        cpu_percent = psutil.cpu_percent(interval=1)
        cpu_count = psutil.cpu_count()
        load_avg = os.getloadavg() if hasattr(os, 'getloadavg') else [0, 0, 0]
        
        return {
            'cpu_percent': cpu_percent,
            'cpu_count': cpu_count,
            'load_avg_1min': load_avg[0],
            'load_avg_5min': load_avg[1],
            'load_avg_15min': load_avg[2]
        }
    
    def should_alert(self, memory_info: Dict) -> bool:
        """Определяет, нужно ли отправлять уведомление"""
        # Проверяем процент использования памяти
        if memory_info['percent_used'] > MEMORY_THRESHOLD_PERCENT:
            return True
        
        # Проверяем абсолютное количество свободной памяти
        if memory_info['available_gb'] < MEMORY_THRESHOLD_GB:
            return True
        
        return False
    
    def format_alert_message(self, memory_info: Dict, disk_info: Dict, cpu_info: Dict) -> str:
        """Форматирует сообщение для отправки в Telegram"""
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        
        # Определяем уровень критичности
        if memory_info['percent_used'] > 95 or memory_info['available_gb'] < 0.5:
            emoji = "🚨"
            level = "КРИТИЧЕСКИЙ"
        elif memory_info['percent_used'] > 90 or memory_info['available_gb'] < 1.0:
            emoji = "⚠️"
            level = "ВЫСОКИЙ"
        else:
            emoji = "⚠️"
            level = "СРЕДНИЙ"
        
        message = f"{emoji} <b>Уведомление о памяти сервера</b>\n"
        message += f"📅 Время: {timestamp}\n"
        message += f"🔴 Уровень: {level}\n\n"
        
        message += f"<b>💾 Память:</b>\n"
        message += f"• Использовано: {memory_info['used_gb']:.1f} ГБ / {memory_info['total_gb']:.1f} ГБ ({memory_info['percent_used']:.1f}%)\n"
        message += f"• Свободно: {memory_info['available_gb']:.1f} ГБ\n"
        message += f"• Swap: {memory_info['swap_used_gb']:.1f} ГБ / {memory_info['swap_total_gb']:.1f} ГБ ({memory_info['swap_percent']:.1f}%)\n\n"
        
        message += f"<b>💽 Диск:</b>\n"
        message += f"• Использовано: {disk_info['used_gb']:.1f} ГБ / {disk_info['total_gb']:.1f} ГБ ({disk_info['percent_used']:.1f}%)\n"
        message += f"• Свободно: {disk_info['free_gb']:.1f} ГБ\n\n"
        
        message += f"<b>🖥️ CPU:</b>\n"
        message += f"• Загрузка: {cpu_info['cpu_percent']:.1f}%\n"
        message += f"• Load Average: {cpu_info['load_avg_1min']:.2f} / {cpu_info['load_avg_5min']:.2f} / {cpu_info['load_avg_15min']:.2f}\n"
        
        return message
    
    def send_telegram_alert(self, message: str) -> bool:
        """Отправляет уведомление в Telegram"""
        url = f"https://api.telegram.org/bot{self.telegram_token}/sendMessage"
        
        data = {
            'chat_id': self.chat_id,
            'text': message,
            'parse_mode': 'HTML',
            'disable_web_page_preview': True
        }
        
        try:
            response = requests.post(url, data=data, timeout=10)
            response.raise_for_status()
            return True
        except Exception as e:
            print(f"Ошибка отправки в Telegram: {e}")
            return False
    
    def send_to_better_stack(self, memory_info: Dict, disk_info: Dict, cpu_info: Dict) -> bool:
        """Отправляет метрики в Better Stack"""
        if not self.better_stack_token or not self.better_stack_source:
            return False
        
        url = f"https://logs.betterstack.com/sources/{self.better_stack_source}/logs"
        
        log_data = {
            'timestamp': datetime.now().isoformat(),
            'level': 'info',
            'message': 'Server memory monitoring',
            'service': 'memory-monitor',
            'metrics': {
                'memory_used_percent': memory_info['percent_used'],
                'memory_available_gb': memory_info['available_gb'],
                'memory_used_gb': memory_info['used_gb'],
                'memory_total_gb': memory_info['total_gb'],
                'swap_used_percent': memory_info['swap_percent'],
                'disk_used_percent': disk_info['percent_used'],
                'disk_free_gb': disk_info['free_gb'],
                'cpu_percent': cpu_info['cpu_percent'],
                'load_avg_1min': cpu_info['load_avg_1min'],
                'load_avg_5min': cpu_info['load_avg_5min'],
                'load_avg_15min': cpu_info['load_avg_15min']
            }
        }
        
        headers = {
            'Authorization': f'Bearer {self.better_stack_token}',
            'Content-Type': 'application/json'
        }
        
        try:
            response = requests.post(url, json=log_data, headers=headers, timeout=10)
            response.raise_for_status()
            return True
        except Exception as e:
            print(f"Ошибка отправки в Better Stack: {e}")
            return False
    
    def run_check(self) -> bool:
        """Выполняет проверку и отправляет уведомления при необходимости"""
        try:
            # Получаем информацию о системе
            memory_info = self.get_memory_info()
            disk_info = self.get_disk_info()
            cpu_info = self.get_cpu_info()
            
            # Отправляем метрики в Better Stack
            self.send_to_better_stack(memory_info, disk_info, cpu_info)
            
            # Проверяем, нужно ли отправлять уведомление
            if self.should_alert(memory_info):
                message = self.format_alert_message(memory_info, disk_info, cpu_info)
                return self.send_telegram_alert(message)
            else:
                print(f"Память в норме: {memory_info['available_gb']:.1f} ГБ свободно ({memory_info['percent_used']:.1f}% использовано)")
                return True
                
        except Exception as e:
            print(f"Ошибка при проверке памяти: {e}")
            return False

def main():
    """Основная функция"""
    try:
        monitor = MemoryMonitor()
        success = monitor.run_check()
        
        if success:
            print("Проверка памяти завершена успешно")
            sys.exit(0)
        else:
            print("Ошибка при проверке памяти")
            sys.exit(1)
            
    except Exception as e:
        print(f"Критическая ошибка: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()
