import sqlite3
import tempfile
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock

import pytest


@pytest.fixture()
def sample_docs_file(tmp_path: Path) -> Path:
    """Создаёт временный файл документации для тестов."""
    content = """============================================================
ВНУТРЕННЯЯ ДОКУМЕНТАЦИЯ КОМПАНИИ TECHFLOW INC.
============================================================

------------------------------------------------------------
1. ОБЩАЯ ИНФОРМАЦИЯ О КОМПАНИИ
------------------------------------------------------------

TechFlow Inc. — IT компания основанная в 2018 году в Риге, Латвия.
Генеральный директор: Алексей Громов.
Количество сотрудников: 47 человек.

------------------------------------------------------------
2. ПОЛИТИКА ОТПУСКОВ
------------------------------------------------------------

Каждый сотрудник получает 42 рабочих дня оплачиваемого отпуска в год.
Минимальная часть отпуска — 5 рабочих дней подряд.
Максимальная длина одного отпуска — 21 рабочий день.
Неиспользованный отпуск переносится на следующий год, но не более 14 дней.

------------------------------------------------------------
3. ПРАВИЛА ПЕРЕРАБОТОК
------------------------------------------------------------

Переработка с 18:00 до 22:00 оплачивается по ставке x1.5.
Переработка после 22:00 оплачивается по ставке x2.
Максимальное количество переработок — 20 часов в месяц.
Работа в субботу оплачивается по ставке x2.
Работа в воскресенье оплачивается по ставке x3.

============================================================
КОНЕЦ ДОКУМЕНТА
============================================================
"""
    docs_file = tmp_path / "test_docs.txt"
    docs_file.write_text(content, encoding="utf-8")
    return docs_file


@pytest.fixture()
def sample_db_file(tmp_path: Path) -> Path:
    """Создаёт временную SQLite БД с тестовыми сотрудниками."""
    db_path = tmp_path / "test_employees.db"
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()
    cur.execute("""
        CREATE TABLE employees (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            first_name TEXT NOT NULL,
            last_name TEXT NOT NULL,
            position TEXT NOT NULL,
            department TEXT NOT NULL,
            city TEXT NOT NULL,
            salary INTEGER NOT NULL,
            vacation_total INTEGER NOT NULL,
            vacation_used INTEGER NOT NULL,
            start_date TEXT NOT NULL,
            remote_days INTEGER NOT NULL
        )
    """)
    cur.executemany(
        """INSERT INTO employees
           (first_name, last_name, position, department, city,
            salary, vacation_total, vacation_used, start_date, remote_days)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
        [
            ("Иван", "Петров", "Senior Python Developer", "Backend",
             "Рига", 4500, 42, 10, "2021-03-15", 3),
            ("Анна", "Смирнова", "Product Manager", "Product",
             "Рига", 5200, 42, 21, "2020-07-01", 3),
            ("Дмитрий", "Козлов", "Frontend Developer", "Frontend",
             "Москва", 3800, 42, 5, "2023-01-10", 3),
        ],
    )
    conn.commit()
    conn.close()
    return db_path


@pytest.fixture()
def mock_openai_client() -> AsyncMock:
    """Мок OpenAI клиента для тестов LLM сервиса."""
    client = AsyncMock()
    return client
