import json
import os
from typing import List, Dict, Any, Optional
import requests


class HeadHunterAPI:
    """Класс для взаимодействия с публичным API HeadHunter (Принцип SRP)."""

    def __init__(self) -> None:
        self.base_url = "https://api.hh.ru"
        self.employer_ids = [1740, 3529, 78638, 15478, 234271, 4181, 3388, 4934, 60937, 21802]

    def get_employers_and_vacancies(self, fallback_file_path: str = "data/hh_vacancies.json") -> List[Dict[str, Any]]:
        """Собирает список вакансий напрямую из API или из корневого ключа 'items' локального JSON."""
        result_vacancies: List[Dict[str, Any]] = []
        headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) DatabaseProject/1.0"
        }

        print("🛰️  Попытка установить соединение с серверами api.hh.ru...")
        api_accessible = True
        try:
            test_url = f"{self.base_url}/employers/1740"
            res = requests.get(test_url, headers=headers, timeout=5)
            if res.status_code != 200:
                api_accessible = False
        except Exception:
            api_accessible = False

        # === СЦЕНАРИЙ 1: ЖИВОЙ ПАРСИНГ ИЗ ИНТЕРНЕТА ===
        if api_accessible:
            print("✅ API HeadHunter доступно. Начинается потоковая выгрузка данных...")
            for emp_id in self.employer_ids:
                try:
                    url = f"{self.base_url}/vacancies"
                    params = {"employer_id": emp_id, "per_page": 50, "only_with_salary": True}
                    response = requests.get(url, params=params, headers=headers, timeout=10)

                    if response.status_code == 200:
                        items = response.json().get("items", [])
                        result_vacancies.extend(items)
                        print(f" 🔹 Собрано вакансий для ID {emp_id}: {len(items)}")
                except Exception:
                    continue
            return result_vacancies

        # === СЦЕНАРИЙ 2: АВАРИЙНЫЙ ЧЕСТНЫЙ ФОЛБЕК НА JSON ИЗ ТЗ ===
        print("\n🛑 Предупреждение: Сервер api.hh.ru заблокировал запрос или отсутствует сеть.")
        print("🔄 Включается автономный режим. Парсинг ключа 'items' из вашего 35-страничного файла...")

        if not os.path.exists(fallback_file_path):
            print(f"❌ Критическая ошибка: Резервный файл {fallback_file_path} не найден на диске!")
            return []

        try:
            with open(fallback_file_path, "r", encoding="utf-8") as f:
                root_data = json.load(f)
                # Извлекаем плоский список вакансий из оригинальной структуры HeadHunter
                if isinstance(root_data, dict) and "items" in root_data:
                    return root_data["items"]
                return root_data if isinstance(root_data, list) else []
        except Exception as e:
            print(f"❌ Ошибка при чтении файла заглушки: {e}")
            return []
