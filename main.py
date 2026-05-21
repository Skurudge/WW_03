import os
import sys
from dotenv import load_dotenv
import psycopg2

from src.db_creator import create_database, create_tables, insert_data_to_db
from src.db_manager import DBManager
from src.hh_api import HeadHunterAPI

# Загружаем конфигурацию доступа к PostgreSQL из файла .env
load_dotenv()


def get_db_connection_params() -> dict:
    """Собирает параметры подключения к серверу PostgreSQL из переменных среды."""
    return {
        "host": os.getenv("DB_HOST", "localhost"),
        "port": os.getenv("DB_PORT", "5432"),
        "user": os.getenv("DB_USER", "postgres"),
        "password": os.getenv("DB_PASSWORD", "")
    }


def display_menu() -> None:
    """Отображает интерактивное меню аналитики в консоли."""
    print("\n" + "=" * 65)
    print("💼 СИСТЕМА АНАЛИТИКИ ВАКАНСИЙ КРУПНЕЙШИХ ИТ-КОМПАНHeader (HH) 💼")
    print("=" * 65)
    print("1. Показать список компаний и количество открытых вакансий")
    print("2. Вывести список всех вакансий (Компания, Должность, Зарплата)")
    print("3. Рассчитать среднюю начальную зарплату по всем вакансиям")
    print("4. Найти вакансии с оплатой выше средней по рынку")
    print("5. Выполнить поиск вакансий по ключевому слову (например, Python)")
    print("0. Завершить работу программы")
    print("=" * 65)


def main() -> None:
    """Основной конвейер оркестрации и управления проектом."""
    # Шаг 1: Извлекаем параметры доступа
    params = get_db_connection_params()
    target_db = "hh_analytics"

    # Проводим первичную валидацию доступности сервера PostgreSQL
    try:
        conn = psycopg2.connect(dbname="postgres", client_encoding="win1251", **params)
        conn.close()
    except Exception as e:
        print(f"❌ Ошибка авторизации СУБД. Проверьте ваш файл .env и пароль.\nДетали: {e}")
        sys.exit(1)

    print("🚀 Инициализация аналитической платформы...")

    # Шаг 2: Автоматическое развертывание структуры БД PostgreSQL с нуля
    create_database(params, target_db)
    create_tables(params, target_db)

    # Шаг 3: Сбор данных через API HeadHunter
    hh_client = HeadHunterAPI()
    # Скрипт попытается выгрузить живые данные, либо бесшовно прочитает локальный JSON при лимитах
    extracted_data = hh_client.get_employers_and_vacancies(fallback_file_path="data/hh_vacancies.json")

    if not extracted_data:
        print("❌ Ошибка: Не удалось собрать данные для первоначального заполнения таблиц. Завершение.")
        sys.exit(1)

    # Шаг 4: Заливка и миграция данных в таблицы PostgreSQL
    print("\n💾 Импорт и структурирование данных в СУБД PostgreSQL...")
    insert_data_to_db(params, target_db, extracted_data)
    print("✅ База данных успешно заполнена и готова к работе.")

    # Инициализируем менеджер выполнения SQL-запросов
    db_manager = DBManager(params, target_db)

    # Шаг 5: Интерактивный цикл работы консольного меню пользователя
    while True:
        display_menu()
        choice = input("Выберите аналитическое действие (0-5): ").strip()

        if choice == "1":
            print("\n📊 КОЛИЧЕСТВО ВАКАНСИЙ ПО ОРГАНИЗАЦИЯМ:")
            companies = db_manager.get_companies_and_vacancies_count()
            for row in companies:
                print(f" ▪️ Компания: {row[0]:<20} | Открытых вакансий: {row[1]}")

        elif choice == "2":
            print("\n📋 СПИСОК ВСЕХ ДОСТУПНЫХ ВАКАНСИЙ:")
            vacancies = db_manager.get_all_vacancies()
            for i, row in enumerate(vacancies, 1):
                salary = f"{row[2]} руб." if row[2] else "Зарплата не указана"
                print(f"{i}. [{row[0]}] {row[1]} ➡️ {salary} | Ссылка: {row[3]}")

        elif choice == "3":
            avg_salary = db_manager.get_avg_salary()
            print(f"\n💵 Средняя начальная зарплата по рынку ИТ-гигантов составляет: {avg_salary} руб.")

        elif choice == "4":
            avg_salary = db_manager.get_avg_salary()
            print(f"\n🔝 ВАКАНСИИ С ОПЛАТОЙ ВЫШЕ СРЕДНЕЙ ({avg_salary} руб.):")
            high_vacancies = db_manager.get_vacancies_with_higher_salary()
            for i, row in enumerate(high_vacancies, 1):
                print(f"{i}. [{row[0]}] {row[1]} ➡️ {row[2]} руб. | Ссылка: {row[3]}")

        elif choice == "5":
            keyword = input("🔍 Введите ключевое слово для поиска (например, python или аналитик): ").strip()
            if not keyword:
                print("❌ Ключевое слово для фильтрации не может быть пустым.")
                continue

            print(f"\n🎯 РЕЗУЛЬТАТЫ ПОИСКА ПО КЛЮЧЕВОМУ СЛОВУ '{keyword}':")
            matched_vacancies = db_manager.get_vacancies_with_keyword(keyword)

            if not matched_vacancies:
                print(f"   По запросу '{keyword}' совпадений в базе данных не обнаружено.")
            else:
                for i, row in enumerate(matched_vacancies, 1):
                    salary = f"{row[2]} руб." if row[2] else "Не указана"
                    print(f"{i}. [{row[0]}] {row[1]} ➡️ {salary} | Ссылка: {row[3]}")

        elif choice == "0":
            print("\n👋 Работа с аналитической платформой завершена. Всего доброго!")
            break
        else:
            print("❌ Некорректный ввод. Пожалуйста, выберите пункт меню от 0 до 5.")


if __name__ == "__main__":
    main()

