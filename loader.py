import sys
import runpy
import os
from hook import PyDetectHooker

if __name__ == "__main__":
    # Проверка наличия аргументов командной строки от системного загрузчика
    if len(sys.argv) < 2:
        print("[!] Ошибка: Не указан путь к целевому скрипту.")
        sys.exit(1)

    target_script = sys.argv[1]
    
    # Определение директории для сохранения дампов перехваченного кода
    log_dir = os.environ.get('TEMP', 'C:\\Windows\\Temp')

    try:
        # Инициализация и глобальная установка хуков
        hooker = PyDetectHooker(log_directory=log_dir)
        hooker.install_hooks()

        # Динамическое выполнение целевого скрипта в защищенном окружении
        runpy.run_path(target_script, run_name="__main__")
        
    except Exception as e:
        print(f"[!] Критическая ошибка при инициализации PyDetect: {e}")
        sys.exit(1)