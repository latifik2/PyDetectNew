import subprocess
import logging
import os
import sys
import venv
import shutil
import tempfile

class PayloadBuilder:
    """
    Модуль безопасной упаковки перехваченных скриптов в EXE.
    Использует временные директории (Staging) и одноразовые venv.
    """
    def __init__(self, target_payload_path: str, output_dir: str):
        self.target_payload = target_payload_path
        self.output_dir = output_dir
        
        logging.basicConfig(level=logging.INFO, format='%(asctime)s | %(levelname)s | %(message)s')

    def build_executable(self) -> str:
        """Полный цикл: Staging -> pipreqs -> venv -> компиляция."""
        # Получаем имя без расширения (например, dump_123456789)
        exe_name = os.path.splitext(os.path.basename(self.target_payload))[0]
        
        # Создаем временную папку, которая САМА удалится при выходе из блока `with`
        with tempfile.TemporaryDirectory(prefix=f"pydetect_{exe_name}_") as staging_dir:
            logging.info(f"Создан изолированный сборочный цех: {staging_dir}")
            
            # 1. КОПИРУЕМ .log в .py, чтобы pipreqs его увидел
            staging_payload = os.path.join(staging_dir, f"{exe_name}.py")
            shutil.copy2(self.target_payload, staging_payload)
            
            # 2. Анализ зависимостей ИСКЛЮЧИТЕЛЬНО для этой временной папки
            req_path = os.path.join(staging_dir, "requirements.txt")
            try:
                subprocess.run(
                    [sys.executable, "-m", "pipreqs.pipreqs", staging_dir, "--force"],
                    check=True, stdout=subprocess.DEVNULL
                )
            except subprocess.CalledProcessError as e:
                logging.error(f"Ошибка при анализе зависимостей (pipreqs): {e}")

            # 3. Инициализация venv внутри временной папки
            venv_dir = os.path.join(staging_dir, ".venv")
            logging.info("Развертывание изолированного venv...")
            venv.create(venv_dir, with_pip=True)

            venv_python = os.path.join(venv_dir, "Scripts", "python.exe")
            venv_pyinstaller = os.path.join(venv_dir, "Scripts", "pyinstaller.exe")

            try:
                # 4. Установка PyInstaller и найденных зависимостей вируса
                install_cmd = [venv_python, "-m", "pip", "install", "pyinstaller"]
                if os.path.exists(req_path):
                    logging.info("Найдены сторонние зависимости. Выполняется установка...")
                    install_cmd.extend(["-r", req_path])
                else:
                    logging.info("Сторонних зависимостей не найдено. Используются стандартные библиотеки.")
                
                subprocess.run(install_cmd, check=True, stdout=subprocess.DEVNULL)

                # 5. Вызов компилятора на нашем скопированном .py файле
                logging.info(f"Начало компиляции {exe_name}.py...")
                pyinstaller_args = [
                    venv_pyinstaller, staging_payload,
                    '--onefile', '--noconsole', '--noconfirm', '--clean',
                    f'--distpath={self.output_dir}', f'--name={exe_name}'
                ]
                subprocess.run(pyinstaller_args, check=True, stdout=subprocess.DEVNULL)
                
                # Проверка успешности сборки
                compiled_path = os.path.join(self.output_dir, f"{exe_name}.exe")
                if os.path.exists(compiled_path):
                    logging.info(f"Артефакт успешно упакован: {compiled_path}")
                    return compiled_path
                else:
                    logging.error("Файл не был создан компилятором.")
                    return ""

            except subprocess.CalledProcessError as e:
                logging.error(f"Сбой в процессе сборки артефакта: {e}")
                return ""
            
            # При выходе из блока with папка staging_dir (и venv внутри неё) удаляется автоматически!