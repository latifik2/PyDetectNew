import builtins
import logging
import os

class PyDetectHooker:
    """
    Класс для перехвата встроенных функций компиляции и выполнения кода.
    Инкапсулирует оригинальные указатели для предотвращения рекурсии.
    """
    def __init__(self, log_directory: str):
        self._is_installed = False
        self._log_path = os.path.join(log_directory, 'pydetect_payloads.log')
        
        # Сохранение ссылок на оригинальные функции интерпретатора
        self._original_exec = builtins.exec
        self._original_eval = builtins.eval
        self._original_compile = builtins.compile
        
        self._setup_logger()

    def _setup_logger(self):
        logging.basicConfig(
            filename=self._log_path,
            level=logging.INFO,
            format='%(asctime)s | %(levelname)s | %(message)s'
        )

    def _dump_payload(self, caller_name: str, payload: any):
        """Анализ и сохранение перехваченной полезной нагрузки."""
        if isinstance(payload, (str, bytes)):
            separator = "-" * 40
            logging.info(f"Обнаружен вызов {caller_name}. Содержимое:\n{payload}\n{separator}")

    def _hooked_exec(self, *args, **kwargs):
        if args:
            self._dump_payload("EXEC", args[0])
        # Возврат управления оригинальной безопасной функции
        return self._original_exec(*args, **kwargs)

    def _hooked_eval(self, *args, **kwargs):
        if args:
            self._dump_payload("EVAL", args[0])
        return self._original_eval(*args, **kwargs)

    def _hooked_compile(self, *args, **kwargs):
        if args:
            self._dump_payload("COMPILE", args[0])
        return self._original_compile(*args, **kwargs)

    def install_hooks(self):
        """Глобальная подмена функций в пространстве имен builtins."""
        if not self._is_installed:
            builtins.exec = self._hooked_exec
            builtins.eval = self._hooked_eval
            builtins.compile = self._hooked_compile
            self._is_installed = True
            logging.info("Инициализация хуков PyDetect успешно завершена.")

# Пример использования, вызываемый из loader.py
if __name__ == "__main__":
    hooker = PyDetectHooker(log_directory=os.environ.get('TEMP', 'C:\\'))
    hooker.install_hooks()