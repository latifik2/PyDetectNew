import logging
import os
import sys
from orchestrator import PyDetectOrchestrator

# Конфигурационные параметры системы
CONFIG = {
    # Директория, куда модуль hook.py сохраняет текстовые дампы
    "LOG_DIR": r"D:\everything\diploma\мага\PyDetectNew\dumps",         
    # Директория для временного хранения собранных EXE-артефактов
    "OUTPUT_DIR": r"D:\everything\diploma\мага\PyDetectNew\bin",  
    # Параметры подключения к CAPEv2
    "API_URL": "http://192.168.0.103:8000/",  # Пример адреса песочницы
    "API_TOKEN": "YOUR_SECRET_API_TOKEN",    # Токен из веб-интерфейса CAPE
}

def setup_logging():
    """Настройка системы логирования для главного сервиса."""
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s | %(levelname)s | %(message)s',
        handlers=[
            logging.FileHandler("pydetect_service.log", encoding='utf-8'),
            logging.StreamHandler(sys.stdout)
        ]
    )

def main():
    setup_logging()
    logging.info("=== Инициализация системы PyDetect ===")

    # Автоматическое создание необходимых директорий при первом запуске
    for key in ["LOG_DIR", "OUTPUT_DIR"]:
        path = CONFIG[key]
        if not os.path.exists(path):
            try:
                os.makedirs(path)
                logging.info(f"Создана рабочая директория: {path}")
            except Exception as e:
                logging.error(f"Критическая ошибка создания директории {path}: {e}")
                sys.exit(1)

    # Инициализация оркестратора со всеми зависимостями
    orchestrator = PyDetectOrchestrator(
        log_dir=CONFIG["LOG_DIR"],
        output_dir=CONFIG["OUTPUT_DIR"],
        api_url=CONFIG["API_URL"],
        api_token=CONFIG["API_TOKEN"]
    )

    logging.info("Система готова к работе. Запуск фонового мониторинга...")

    try:
        # Запуск бесконечного цикла обработки
        orchestrator.run()
    except KeyboardInterrupt:
        logging.info("Система остановлена пользователем.")
    except Exception as e:
        logging.critical(f"Непредвиденная ошибка в работе сервиса: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()