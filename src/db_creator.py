from typing import Dict, Any, List
import psycopg2


def create_database(params: Dict[str, Any], db_name: str) -> None:
    """Подключается к серверу PostgreSQL и автоматически создает новую БД."""
    conn = psycopg2.connect(dbname="postgres", **params)
    conn.autocommit = True
    cur = conn.cursor()
    try:
        cur.execute(f"SELECT 1 FROM pg_database WHERE datname = '{db_name}'")
        exists = cur.fetchone()
        if not exists:
            cur.execute(f"CREATE DATABASE {db_name}")
    except Exception as e:
        print(f"❌ Ошибка при создании базы данных: {e}")
    finally:
        cur.close()
        conn.close()


def create_tables(params: Dict[str, Any], db_name: str) -> None:
    """Создает связанные таблицы employers и vacancies в целевой БД."""
    conn = psycopg2.connect(dbname=db_name, **params)
    with conn.cursor() as cur:
        cur.execute("""
            CREATE TABLE IF NOT EXISTS employers (
                employer_id INT PRIMARY KEY,
                name VARCHAR(255) NOT NULL,
                url VARCHAR(255)
            )
        """)
        cur.execute("""
            CREATE TABLE IF NOT EXISTS vacancies (
                vacancy_id INT PRIMARY KEY,
                employer_id INT REFERENCES employers(employer_id) ON DELETE CASCADE,
                title VARCHAR(255) NOT NULL,
                salary_from INT,
                salary_to INT,
                currency VARCHAR(10),
                url VARCHAR(255)
            )
        """)
    conn.commit()
    conn.close()


def insert_data_to_db(params: Dict[str, Any], db_name: str, vacancies_list: List[Dict[str, Any]]) -> None:
    """Заполняет таблицы БД, адаптируясь под сырую структуру ответа HeadHunter API."""
    conn = psycopg2.connect(dbname=db_name, **params)
    with conn.cursor() as cur:
        for item in vacancies_list:
            # Извлекаем блок работодателя из вакансии
            employer = item.get("employer")
            if not employer or not employer.get("id"):
                continue  # Пропускаем, если нет данных о компании

            employer_id = int(employer["id"])
            employer_name = employer.get("name", "Неизвестный работодатель")
            employer_url = employer.get("alternate_url", "")

            # 1. Безопасно вставляем/обновляем работодателя (UPSERT)
            cur.execute(
                """
                INSERT INTO employers (employer_id, name, url)
                VALUES (%s, %s, %s)
                ON CONFLICT (employer_id) DO UPDATE 
                SET name = EXCLUDED.name, url = EXCLUDED.url
                """,
                (employer_id, employer_name, employer_url)
            )

            # Извлекаем блок зарплаты
            salary = item.get("salary") or {}

            vacancy_id = int(item.get("id", 0))
            title = item.get("name", "Не указано")
            salary_from = salary.get("from")
            salary_to = salary.get("to")
            currency = salary.get("currency", "RUR")
            vacancy_url = item.get("alternate_url", "")

            # 2. Вставляем вакансию
            cur.execute(
                """
                INSERT INTO vacancies (vacancy_id, employer_id, title, salary_from, salary_to, currency, url)
                VALUES (%s, %s, %s, %s, %s, %s, %s)
                ON CONFLICT (vacancy_id) DO NOTHING
                """,
                (vacancy_id, employer_id, title, salary_from, salary_to, currency, vacancy_url)
            )

    conn.commit()
    conn.close()
