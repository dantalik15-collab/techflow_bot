from pathlib import Path
from unittest.mock import patch

import pytest

from bot.services.employees import EmployeeService


@pytest.fixture()
def employee_service(sample_db_file: Path) -> EmployeeService:
    """Сервис сотрудников с тестовой БД."""
    with patch("bot.services.employees.settings") as mock_settings:
        mock_settings.db_path = str(sample_db_file)
        service = EmployeeService()
        # Подменяем путь напрямую, т.к. он читается в __init__
        service._db_path = sample_db_file
        return service


class TestGetEmployeeInfo:
    """Тесты поиска сотрудника по имени."""

    async def test_find_by_first_name(
        self, employee_service: EmployeeService
    ) -> None:
        result = await employee_service.get_employee_info("Иван")

        assert "Иван" in result
        assert "Петров" in result
        assert "4500" in result

    async def test_find_by_last_name(
        self, employee_service: EmployeeService
    ) -> None:
        result = await employee_service.get_employee_info("Смирнова")

        assert "Анна" in result
        assert "Product Manager" in result

    async def test_find_by_full_name(
        self, employee_service: EmployeeService
    ) -> None:
        result = await employee_service.get_employee_info("Иван Петров")

        assert "Senior Python Developer" in result

    async def test_returns_not_found_message(
        self, employee_service: EmployeeService
    ) -> None:
        result = await employee_service.get_employee_info("Никто")

        assert "не найден" in result

    async def test_vacation_calculation(
        self, employee_service: EmployeeService
    ) -> None:
        """Проверяет корректный расчёт остатка отпуска."""
        result = await employee_service.get_employee_info("Иван")

        # 42 - 10 = 32 дня осталось
        assert "осталось 32" in result

    async def test_case_insensitive_search(
        self, employee_service: EmployeeService
    ) -> None:
        result = await employee_service.get_employee_info("иван")

        assert "Иван" in result


class TestListEmployees:
    """Тесты фильтрации списка сотрудников."""

    async def test_list_all_employees(
        self, employee_service: EmployeeService
    ) -> None:
        result = await employee_service.list_employees()

        assert "Найдено сотрудников: 3" in result

    async def test_filter_by_department(
        self, employee_service: EmployeeService
    ) -> None:
        result = await employee_service.list_employees(department="Backend")

        assert "Иван" in result
        assert "Анна" not in result

    async def test_filter_by_city(
        self, employee_service: EmployeeService
    ) -> None:
        result = await employee_service.list_employees(city="Москва")

        assert "Дмитрий" in result
        assert "Иван" not in result

    async def test_filter_no_results(
        self, employee_service: EmployeeService
    ) -> None:
        result = await employee_service.list_employees(department="HR")

        assert "не найдены" in result

    async def test_combined_filters(
        self, employee_service: EmployeeService
    ) -> None:
        result = await employee_service.list_employees(
            department="Backend", city="Рига"
        )

        assert "Иван" in result
        assert "Дмитрий" not in result  # Дмитрий в Москве


class TestAggregations:
    """Тесты агрегированных запросов для графиков."""

    async def test_salary_by_department(
        self, employee_service: EmployeeService
    ) -> None:
        result = await employee_service.get_salary_by_department()

        assert "Backend" in result
        assert result["Backend"] == [4500]
        assert "Product" in result
        assert "Frontend" in result

    async def test_count_by_city(
        self, employee_service: EmployeeService
    ) -> None:
        result = await employee_service.get_count_by_city()

        assert result["Рига"] == 2
        assert result["Москва"] == 1
