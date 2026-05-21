from typing import List, Dict, Any, Tuple, Optional
import psycopg2


class DBManager:
    """Класс для выполнения аналитических выборок из БД PostgreSQL (Принцип SRP)."""

    def __init__(self, connection_params: Dict[str, Any], db_name: str = "hh_analytics") -> None:
        self.params = connection_params
        self.db_name = db_name

    def _execute_query(self, query: str, params: Optional[Tuple[Any, ...]] = None) -> List[Any]:
        """Внутренний инкапсулированный метод для безопасного выполнения SELECT-запросов."""
        # Подключаемся с кодировкой win1251 для стабильности вывода кириллицы в Windows
        conn = psycopg2.connect(dbname=self.db_name, client_encoding="win1251", **self.params)
        try:
            with conn.cursor() as cur:
                cur.execute(query, params)
                return cur.fetchall()
        except Exception as e:
            print(f"❌ Ошибка при выполнении SQL-запроса: {e}")
            return []
        finally:
            conn.close()

    def get_companies_and_vacancies_count(self) -> List[Any]:
        """Получает список всех компаний и количество вакансий у каждой компании.

        Использует связывание JOIN и группировку GROUP BY.
        """
        query = """
            SELECT employers.name, COUNT(vacancies.vacancy_id) AS v_count
            FROM employers
            LEFT JOIN vacancies ON employers.employer_id = vacancies.employer_id
            GROUP BY employers.name
            ORDER BY v_count DESC;
        """
        return self._execute_query(query)

    def get_all_vacancies(self) -> List[Any]:
        """Получает список всех вакансий.

        Возвращает: название компании, название вакансии, зарплату (от) и ссылку.
        """
        query = """
            SELECT employers.name, vacancies.title, vacancies.salary_from, vacancies.url
            FROM vacancies
            JOIN employers ON vacancies.employer_id = employers.employer_id
            ORDER BY vacancies.salary_from DESC NULLS LAST;
        """
        return self._execute_query(query)

    def get_avg_salary(self) -> float:
        """Получает среднюю начальную зарплату по всем вакансиям.

        Использует агрегатную функцию AVG.
        """
        query = """
            SELECT AVG(salary_from) FROM vacancies 
            WHERE salary_from IS NOT NULL AND currency = 'RUR';
        """
        result = self._execute_query(query)
        if result and result[0][0] is not None:
            return round(float(result[0][0]), 2)
        return 0.0

    def get_vacancies_with_higher_salary(self) -> List[Any]:
        """Получает список всех вакансий, у которых зарплата выше средней по всем вакансиям.

        Использует подзапрос в секции WHERE.
        """
        query = """
            SELECT employers.name, vacancies.title, vacancies.salary_from, vacancies.url
            FROM vacancies
            JOIN employers ON vacancies.employer_id = employers.employer_id
            WHERE vacancies.salary_from > (
                SELECT AVG(salary_from) FROM vacancies WHERE salary_from IS NOT NULL AND currency = 'RUR'
            )
            ORDER BY vacancies.salary_from DESC;
        """
        return self._execute_query(query)

    def get_vacancies_with_keyword(self, keyword: str) -> List[Any]:
        """Получает список вакансий, в названии которых содержится переданное ключевое слово.

        Использует оператор ILIKE для регистронезависимого поиска на Windows.
        """
        query = """
            SELECT employers.name, vacancies.title, vacancies.salary_from, vacancies.url
            FROM vacancies
            JOIN employers ON vacancies.employer_id = employers.employer_id
            WHERE vacancies.title ILIKE %s
            ORDER BY vacancies.salary_from DESC NULLS LAST;
        """
        search_param = f"%{keyword}%"
        return self._execute_query(query, (search_param,))
