import logging
from pathlib import Path

import aiosqlite

from bot.config import settings

logger = logging.getLogger(__name__)


class EmployeeService:
    """Асинхронный сервис для работы с базой сотрудников."""

    def __init__(self) -> None:
        self._db_path = Path(settings.db_path)

    async def get_employee_info(self, name: str) -> str:
        """Поиск сотрудника по имени или фамилии.

        Args:
            name: Имя, фамилия или полное имя сотрудника.

        Returns:
            Форматированная строка с данными сотрудника.
        """
        async with aiosqlite.connect(self._db_path) as db:
            # LOWER() в SQLite не работает с кириллицей,
            # поэтому регистрируем Python-функцию для сравнения
            await db.create_function(
                "UNICODE_LOWER", 1, lambda s: s.lower() if s else s
            )
            db.row_factory = aiosqlite.Row

            query = """
                SELECT first_name, last_name, position, department, city,
                       salary, vacation_total, vacation_used, start_date,
                       remote_days
                FROM employees
                WHERE UNICODE_LOWER(first_name) LIKE UNICODE_LOWER(?)
                   OR UNICODE_LOWER(last_name) LIKE UNICODE_LOWER(?)
                   OR UNICODE_LOWER(first_name || ' ' || last_name) LIKE UNICODE_LOWER(?)
            """
            pattern = f"%{name.strip()}%"

            async with db.execute(query, (pattern, pattern, pattern)) as cur:
                rows = await cur.fetchall()

        if not rows:
            return f"Сотрудник '{name}' не найден в базе данных."

        results: list[str] = []
        for row in rows:
            vacation_left = row["vacation_total"] - row["vacation_used"]
            results.append(
                f"👤 {row['first_name']} {row['last_name']}\n"
                f"  Должность: {row['position']}\n"
                f"  Отдел: {row['department']}\n"
                f"  Город: {row['city']}\n"
                f"  Зарплата: {row['salary']} EUR\n"
                f"  Отпуск: {row['vacation_used']}/{row['vacation_total']} "
                f"дней использовано (осталось {vacation_left})\n"
                f"  Дата начала: {row['start_date']}\n"
                f"  Удалённых дней в неделю: {row['remote_days']}"
            )

        return "\n\n".join(results)

    async def list_employees(
        self,
        department: str | None = None,
        city: str | None = None,
    ) -> str:
        """Список сотрудников с фильтрацией.

        Args:
            department: Фильтр по отделу.
            city: Фильтр по городу.

        Returns:
            Форматированный список сотрудников.
        """
        query = "SELECT first_name, last_name, position, department, city, salary FROM employees"
        conditions: list[str] = []
        params: list[str] = []

        if department:
            conditions.append("LOWER(department) LIKE LOWER(?)")
            params.append(f"%{department}%")
        if city:
            conditions.append("LOWER(city) LIKE LOWER(?)")
            params.append(f"%{city}%")

        if conditions:
            query += " WHERE " + " AND ".join(conditions)

        query += " ORDER BY department, last_name"

        async with aiosqlite.connect(self._db_path) as db:
            db.row_factory = aiosqlite.Row
            async with db.execute(query, params) as cur:
                rows = await cur.fetchall()

        if not rows:
            filters = []
            if department:
                filters.append(f"отдел='{department}'")
            if city:
                filters.append(f"город='{city}'")
            filter_str = ", ".join(filters) if filters else "без фильтров"
            return f"Сотрудники не найдены ({filter_str})."

        lines = [f"Найдено сотрудников: {len(rows)}\n"]
        for row in rows:
            lines.append(
                f"• {row['first_name']} {row['last_name']} — "
                f"{row['position']} ({row['department']}, {row['city']})"
            )

        return "\n".join(lines)

    async def get_salary_by_department(self) -> dict[str, list[int]]:
        """Зарплаты сгруппированные по отделам (для графиков)."""
        query = """
            SELECT department, salary
            FROM employees
            ORDER BY department
        """
        result: dict[str, list[int]] = {}

        async with aiosqlite.connect(self._db_path) as db:
            db.row_factory = aiosqlite.Row
            async with db.execute(query) as cur:
                async for row in cur:
                    dept = row["department"]
                    result.setdefault(dept, []).append(row["salary"])

        return result

    async def get_count_by_city(self) -> dict[str, int]:
        """Количество сотрудников по городам (для графиков)."""
        query = """
            SELECT city, COUNT(*) as cnt
            FROM employees
            GROUP BY city
            ORDER BY cnt DESC
        """
        async with aiosqlite.connect(self._db_path) as db:
            db.row_factory = aiosqlite.Row
            async with db.execute(query) as cur:
                rows = await cur.fetchall()

        return {row["city"]: row["cnt"] for row in rows}
