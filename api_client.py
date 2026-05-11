import time
import requests
import logging
import os
from typing import Dict, Any

class CapeApiClient:
    """
    Модуль сетевого взаимодействия с CAPEv2 (Consumer).
    Отвечает исключительно за логистику файлов и получение сырых отчетов.
    """
    def __init__(self, api_url: str, api_token: str):
        self.api_url = api_url.rstrip('/')
        self.headers = {"Authorization": f"Token {api_token}"}
        
        # Таблица маршрутизации: task_id -> PID процесса в отладчике
        self.active_tasks: Dict[int, int] = {} 

    def submit_payload(self, file_path: str, process_pid: int) -> int:
        """Отправка артефакта из очереди и привязка его к PID."""
        endpoint = f"{self.api_url}/apiv2/tasks/create/file/"
        logging.info(f"Отправка файла {os.path.basename(file_path)} в CAPEv2...")
        try:
            with open(file_path, 'rb') as payload_file:
                files = {'file': (file_path, payload_file)}
                response = requests.post(endpoint, headers=self.headers, files=files)
                
                if response.status_code == 200:
                    task_id = response.json().get("data", {}).get("task_ids", [0])[0]
                    self.active_tasks[task_id] = process_pid
                    logging.info(f"Файл принят песочницей! Назначен Task ID: {task_id} (PID: {process_pid})")
                    return task_id
                elif response.status_code == 429:
                    logging.warning("Сработал Rate Limit сервера CAPE. Задача оставлена в очереди.")
                else:
                    # Добавили лог на случай, если сервер вернул 500 или 401
                    logging.error(f"Ошибка отправки. HTTP Код: {response.status_code}, Ответ: {response.text}")
        except Exception as e:
            logging.error(f"Сетевая ошибка API при отправке: {e}")
        return -1

    def poll_and_fetch(self) -> list:
        """Опрос активных задач и загрузка готовых отчетов."""
        ready_reports = []
        for task_id, pid in list(self.active_tasks.items()):
            status_endpoint = f"{self.api_url}/apiv2/tasks/status/{task_id}/"
            try:
                status_res = requests.get(status_endpoint, headers=self.headers)
                
                if status_res.status_code == 200:
                    current_status = status_res.json().get("data", "")
                    logging.info(f"[Task {task_id}] Статус анализа: {current_status}")
                    
                    if current_status == "reported":
                        logging.info(f"[Task {task_id}] Отчет готов! Скачивание JSON-сводки...")
                        
                        # Эндпоинт для скачивания полного отчета
                        report_endpoint = f"{self.api_url}/apiv2/tasks/get/report/{task_id}/"
                        report_res = requests.get(report_endpoint, headers=self.headers)
                        
                        if report_res.status_code == 200:
                            # Берем JSON как есть, массив signatures лежит прямо в корне
                            report_data = report_res.json()
                            
                            ready_reports.append((pid, report_data))
                            del self.active_tasks[task_id] # Удаляем из таблицы маршрутизации
                        else:
                            logging.error(f"Ошибка загрузки отчета для Task {task_id}. Код: {report_res.status_code}")
            except Exception as e:
                logging.error(f"Ошибка поллинга для Task {task_id}: {e}")
                
        return ready_reports