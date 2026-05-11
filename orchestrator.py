import os
import time
import logging
import re
from api_client import CapeApiClient
from analyzer import ThreatAnalyzer
from builder import PayloadBuilder

class PyDetectOrchestrator:
    """
    Главный управляющий компонент (Демон).
    Координирует сборку EXE, сетевое взаимодействие и аналитику в единый цикл.
    """
    def __init__(self, log_dir: str, output_dir: str, api_url: str, api_token: str):
        self.log_dir = log_dir
        self.output_dir = output_dir # Директория для хранения готовых EXE
        self.api_client = CapeApiClient(api_url, api_token)
        self.analyzer = ThreatAnalyzer()

    def run(self):
        """Запуск бесконечного цикла мониторинга и принятия решений."""
        logging.info("Фоновый оркестратор PyDetect запущен и ожидает события.")
        
        while True:
            try:
                # 1. Поиск текстовых дампов и их упаковка в EXE
                self._process_new_payloads()
                
                # 2. Асинхронный запрос готовых отчетов из песочницы
                ready_reports = self.api_client.poll_and_fetch()
                
                # 3. Передача отчетов в анализатор для вынесения вердикта
                for pid, report_data in ready_reports:
                    self.analyzer.analyze_report(pid, report_data)
                    
            except Exception as e:
                logging.error(f"Критическая ошибка в цикле оркестратора: {e}")
            
            # Интервал проверки для снижения нагрузки на CPU и соблюдения лимитов API
            time.sleep(15)

    def _process_new_payloads(self):
        """Пайплайн подготовки: Парсинг PID -> Сборка EXE -> Отправка."""
        for filename in os.listdir(self.log_dir):
            if filename.startswith("dump_") and filename.endswith(".log"):
                filepath = os.path.join(self.log_dir, filename)
                
                # Извлечение PID из имени исходного файла
                match = re.search(r'dump_(\d+)\.log', filename)
                if match:
                    process_pid = int(match.group(1))
                    
                    # Инициализация модуля изолированной сборки
                    builder = PayloadBuilder(target_payload_path=filepath, output_dir=self.output_dir)
                    exe_path = builder.build_executable()
                    
                    if exe_path and os.path.exists(exe_path):
                        # Регистрация скомпилированного EXE в сетевом модуле
                        task_id = self.api_client.submit_payload(exe_path, process_pid)
                        
                        if task_id > 0:
                            # Изоляция файлов для исключения повторной обработки
                            os.rename(filepath, f"{filepath}.processing")
                            os.rename(exe_path, f"{exe_path}.processing")
                    else:
                        logging.error(f"Сбой сборки EXE для PID {process_pid}. Задача отменена.")
                        os.rename(filepath, f"{filepath}.failed")