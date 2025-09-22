"""
Модуль для интеграции с Better Stack Telemetry
Собирает UX-метрики и отправляет их в Better Stack
"""

import os
import time
import json
import requests
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any
from dataclasses import dataclass, asdict
from enum import Enum
import threading
from collections import defaultdict, deque
import logging

logger = logging.getLogger(__name__)

class EventType(Enum):
    """Типы событий для телеметрии"""
    USER_ACTIVITY = "user_activity"
    COMMAND_USAGE = "command_usage"
    INTERACTION_DEPTH = "interaction_depth"
    RESPONSE_TIME = "response_time"
    ERROR = "error"
    DROP_OFF = "drop_off"
    TRAFFIC_SOURCE = "traffic_source"

@dataclass
class UserSession:
    """Сессия пользователя"""
    user_id: int
    username: Optional[str]
    first_seen: datetime
    last_seen: datetime
    message_count: int = 0
    command_count: int = 0
    interaction_depth: int = 0
    current_flow: Optional[str] = None
    traffic_source: Optional[str] = None

@dataclass
class TelemetryEvent:
    """Событие телеметрии"""
    event_type: EventType
    user_id: int
    timestamp: datetime
    data: Dict[str, Any]
    session_id: Optional[str] = None

class BetterStackTelemetry:
    """Класс для работы с Better Stack Telemetry"""
    
    def __init__(self):
        self.token = os.getenv('BETTER_STACK_TOKEN')
        self.source = os.getenv('BETTER_STACK_SOURCE')
        self.base_url = f"https://logs.betterstack.com/sources/{self.source}/logs"
        
        # Кэш для метрик
        self.user_sessions: Dict[int, UserSession] = {}
        self.daily_active_users = set()
        self.weekly_active_users = set()
        self.command_usage = defaultdict(int)
        self.response_times = deque(maxlen=1000)  # Последние 1000 запросов
        self.error_counts = defaultdict(int)
        self.drop_off_points = defaultdict(int)
        
        # Потокобезопасность
        self.lock = threading.Lock()
        
        # Настройки отправки
        self.batch_size = 50
        self.batch_timeout = 30  # секунд
        self.event_queue = deque()
        self.last_batch_send = time.time()
        
        # Запускаем фоновый поток для отправки
        self._start_background_sender()
    
    def _start_background_sender(self):
        """Запускает фоновый поток для отправки событий"""
        def sender():
            while True:
                try:
                    time.sleep(5)  # Проверяем каждые 5 секунд
                    self._send_batch_if_needed()
                except Exception as e:
                    logger.error(f"Ошибка в фоновом отправителе: {e}")
        
        thread = threading.Thread(target=sender, daemon=True)
        thread.start()
    
    def _send_batch_if_needed(self):
        """Отправляет батч событий если нужно"""
        with self.lock:
            current_time = time.time()
            should_send = (
                len(self.event_queue) >= self.batch_size or
                (self.event_queue and current_time - self.last_batch_send > self.batch_timeout)
            )
            
            if should_send:
                self._send_batch()
    
    def _send_batch(self):
        """Отправляет батч событий в Better Stack"""
        if not self.event_queue:
            return
        
        events = []
        while self.event_queue and len(events) < self.batch_size:
            events.append(self.event_queue.popleft())
        
        if not events:
            return
        
        try:
            self._send_events(events)
            self.last_batch_send = time.time()
            logger.info(f"Отправлено {len(events)} событий в Better Stack")
        except Exception as e:
            logger.error(f"Ошибка отправки в Better Stack: {e}")
            # Возвращаем события в очередь
            for event in reversed(events):
                self.event_queue.appendleft(event)
    
    def _send_events(self, events: List[TelemetryEvent]):
        """Отправляет события в Better Stack"""
        if not self.token or not self.source:
            return
        
        headers = {
            'Authorization': f'Bearer {self.token}',
            'Content-Type': 'application/json'
        }
        
        # Подготавливаем данные для отправки
        logs_data = []
        for event in events:
            log_entry = {
                'timestamp': event.timestamp.isoformat(),
                'level': 'info',
                'message': f"{event.event_type.value} event",
                'service': 'telegram-bot',
                'user_id': event.user_id,
                'event_type': event.event_type.value,
                'session_id': event.session_id,
                'data': event.data
            }
            logs_data.append(log_entry)
        
        response = requests.post(
            self.base_url,
            json=logs_data,
            headers=headers,
            timeout=10
        )
        response.raise_for_status()
    
    def track_user_activity(self, user_id: int, username: Optional[str] = None, 
                          traffic_source: Optional[str] = None):
        """Отслеживает активность пользователя"""
        with self.lock:
            now = datetime.now()
            
            # Обновляем или создаем сессию пользователя
            if user_id not in self.user_sessions:
                self.user_sessions[user_id] = UserSession(
                    user_id=user_id,
                    username=username,
                    first_seen=now,
                    last_seen=now,
                    traffic_source=traffic_source
                )
            else:
                session = self.user_sessions[user_id]
                session.last_seen = now
                session.message_count += 1
                if traffic_source and not session.traffic_source:
                    session.traffic_source = traffic_source
            
            # Добавляем в активные пользователи
            self.daily_active_users.add(user_id)
            self.weekly_active_users.add(user_id)
            
            # Создаем событие
            event = TelemetryEvent(
                event_type=EventType.USER_ACTIVITY,
                user_id=user_id,
                timestamp=now,
                data={
                    'username': username,
                    'traffic_source': traffic_source,
                    'message_count': self.user_sessions[user_id].message_count
                }
            )
            self.event_queue.append(event)
    
    def track_command_usage(self, user_id: int, command: str, success: bool = True):
        """Отслеживает использование команд"""
        with self.lock:
            now = datetime.now()
            
            # Обновляем счетчики
            self.command_usage[command] += 1
            if user_id in self.user_sessions:
                self.user_sessions[user_id].command_count += 1
            
            # Создаем событие
            event = TelemetryEvent(
                event_type=EventType.COMMAND_USAGE,
                user_id=user_id,
                timestamp=now,
                data={
                    'command': command,
                    'success': success,
                    'total_usage': self.command_usage[command]
                }
            )
            self.event_queue.append(event)
    
    def track_interaction_depth(self, user_id: int, flow_name: str, step: int, 
                              total_steps: int):
        """Отслеживает глубину взаимодействия в сценарии"""
        with self.lock:
            now = datetime.now()
            
            if user_id in self.user_sessions:
                session = self.user_sessions[user_id]
                session.interaction_depth = max(session.interaction_depth, step)
                session.current_flow = flow_name
            
            # Создаем событие
            event = TelemetryEvent(
                event_type=EventType.INTERACTION_DEPTH,
                user_id=user_id,
                timestamp=now,
                data={
                    'flow_name': flow_name,
                    'step': step,
                    'total_steps': total_steps,
                    'completion_rate': step / total_steps if total_steps > 0 else 0
                }
            )
            self.event_queue.append(event)
    
    def track_response_time(self, user_id: int, response_time_ms: float, 
                          command: Optional[str] = None):
        """Отслеживает время ответа бота"""
        with self.lock:
            now = datetime.now()
            
            # Сохраняем время ответа
            self.response_times.append(response_time_ms)
            
            # Создаем событие
            event = TelemetryEvent(
                event_type=EventType.RESPONSE_TIME,
                user_id=user_id,
                timestamp=now,
                data={
                    'response_time_ms': response_time_ms,
                    'command': command,
                    'average_response_time': self.get_average_response_time()
                }
            )
            self.event_queue.append(event)
    
    def track_error(self, user_id: int, error_type: str, error_message: str, 
                   command: Optional[str] = None):
        """Отслеживает ошибки"""
        with self.lock:
            now = datetime.now()
            
            # Обновляем счетчики ошибок
            self.error_counts[error_type] += 1
            
            # Создаем событие
            event = TelemetryEvent(
                event_type=EventType.ERROR,
                user_id=user_id,
                timestamp=now,
                data={
                    'error_type': error_type,
                    'error_message': error_message,
                    'command': command,
                    'total_errors': self.error_counts[error_type]
                }
            )
            self.event_queue.append(event)
    
    def track_drop_off(self, user_id: int, flow_name: str, step: int, 
                      reason: Optional[str] = None):
        """Отслеживает точки отказа пользователей"""
        with self.lock:
            now = datetime.now()
            
            # Обновляем счетчики отказов
            drop_off_key = f"{flow_name}_step_{step}"
            self.drop_off_points[drop_off_key] += 1
            
            # Создаем событие
            event = TelemetryEvent(
                event_type=EventType.DROP_OFF,
                user_id=user_id,
                timestamp=now,
                data={
                    'flow_name': flow_name,
                    'step': step,
                    'reason': reason,
                    'total_drop_offs': self.drop_off_points[drop_off_key]
                }
            )
            self.event_queue.append(event)
    
    def get_daily_active_users(self) -> int:
        """Возвращает количество активных пользователей за день"""
        with self.lock:
            return len(self.daily_active_users)
    
    def get_weekly_active_users(self) -> int:
        """Возвращает количество активных пользователей за неделю"""
        with self.lock:
            return len(self.weekly_active_users)
    
    def get_command_stats(self) -> Dict[str, int]:
        """Возвращает статистику использования команд"""
        with self.lock:
            return dict(self.command_usage)
    
    def get_average_response_time(self) -> float:
        """Возвращает среднее время ответа"""
        with self.lock:
            if not self.response_times:
                return 0.0
            return sum(self.response_times) / len(self.response_times)
    
    def get_error_stats(self) -> Dict[str, int]:
        """Возвращает статистику ошибок"""
        with self.lock:
            return dict(self.error_counts)
    
    def get_drop_off_stats(self) -> Dict[str, int]:
        """Возвращает статистику отказов"""
        with self.lock:
            return dict(self.drop_off_points)
    
    def get_user_engagement_metrics(self) -> Dict[str, Any]:
        """Возвращает метрики вовлеченности пользователей"""
        with self.lock:
            if not self.user_sessions:
                return {
                    'total_users': 0,
                    'average_messages_per_user': 0,
                    'average_commands_per_user': 0,
                    'average_interaction_depth': 0
                }
            
            total_users = len(self.user_sessions)
            total_messages = sum(session.message_count for session in self.user_sessions.values())
            total_commands = sum(session.command_count for session in self.user_sessions.values())
            total_depth = sum(session.interaction_depth for session in self.user_sessions.values())
            
            return {
                'total_users': total_users,
                'average_messages_per_user': total_messages / total_users,
                'average_commands_per_user': total_commands / total_users,
                'average_interaction_depth': total_depth / total_users,
                'daily_active_users': len(self.daily_active_users),
                'weekly_active_users': len(self.weekly_active_users)
            }
    
    def reset_daily_metrics(self):
        """Сбрасывает дневные метрики (вызывать в начале дня)"""
        with self.lock:
            self.daily_active_users.clear()
    
    def reset_weekly_metrics(self):
        """Сбрасывает недельные метрики (вызывать в начале недели)"""
        with self.lock:
            self.weekly_active_users.clear()

# Глобальный экземпляр телеметрии
telemetry = BetterStackTelemetry()
