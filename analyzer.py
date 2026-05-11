import logging
import os
import signal

class ThreatAnalyzer:
    """
    Модуль скоринга угроз и управления жизненным циклом процессов.
    Реализует математическую модель оценки рисков из Главы 2.
    """
    def __init__(self):
        # Программная реализация взвешенной матрицы индикаторов компрометации
        self.ioc_matrix = {
            "process_injection_ctypes": 100,     # Внедрение кода в память
            "steals_browser_databases": 95,      # Кража БД браузеров
            "steals_crypto_wallets": 90,         # Поиск wallet.dat
            "persistence_autorun": 85,           # Закрепление в автозагрузке
            "stealth_powershell_cmd": 80,        # Скрытый запуск консолей
            "drops_pe_system_dir": 75,           # PE-файлы в System32/Temp
            "network_ip_no_dns": 65,             # IP без DNS-запроса
            "network_non_standard_port": 60,     # Нестандартные порты
            "obfuscation_base64_exec": 50,       # Base64 + exec
            "loads_legit_dll": 40,               # Загрузка сторонних DLL
            "recon_systeminfo": 35,              # Разведка: whoami, tasklist
            "mass_archiving": 30,                # Массовое создание архивов
            "ldap_ad_queries": 25,               # Запросы к Active Directory
            "reads_software_registry": 20,       # Проверка установленного ПО
            "collects_performance_metrics": 15,  # Метрики CPU/RAM
            "writes_event_log": 10,              # Обращение к Event Log
            "json_yaml_config": 0,               # Чтение конфигураций
            "internal_http_logs": 0              # Локальные HTTP запросы
        }

    def analyze_report(self, pid: int, report_data: dict):
        """Парсинг отчета, подсчет баллов и маршрутизация инцидента."""
        signatures = report_data.get("signatures", [])
        total_threat_score = 0
        triggered_iocs = []

        # Агрегация уникальных сработавших сигнатур
        for sig in signatures:
            sig_name = sig.get("name")
            if sig_name in self.ioc_matrix and sig_name not in [i.split(" ")[0] for i in triggered_iocs]:
                weight = self.ioc_matrix[sig_name]
                total_threat_score += weight
                triggered_iocs.append(f"{sig_name} (+{weight})")

        logging.info(f"[PID {pid}] Выявленные IoC: {', '.join(triggered_iocs) if triggered_iocs else 'Отсутствуют'}")
        
        # Применение шкалы принятия решений
        self._apply_verdict(pid, total_threat_score)

    def _apply_verdict(self, pid: int, score: int):
        """Исполнение вердикта на уровне операционной системы."""
        if score >= 80:
            logging.warning(f"[ВЕРДИКТ] Критическая угроза (Score: {score}). Принудительное завершение PID: {pid}")
            try:
                # Отправка сигнала SIGTERM/SIGKILL замороженному процессу
                os.kill(pid, signal.SIGTERM) 
            except Exception as e:
                logging.error(f"Сбой при завершении процесса {pid}: {e}")
                
        elif 40 <= score <= 79:
            logging.warning(f"[ВЕРДИКТ] Подозрительная активность (Score: {score}). PID: {pid}. Ожидание ручного анализа.")
            # Генерация алерта для корпоративной системы мониторинга (SOC)
            
        else:
            logging.info(f"[ВЕРДИКТ] Легитимное ПО (Score: {score}). Разблокировка PID: {pid}")
            # Уведомление загрузчика C++ о необходимости возобновления потоков