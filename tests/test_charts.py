from pathlib import Path
from unittest.mock import AsyncMock, patch

import pytest

from bot.services.charts import ChartService
from bot.services.employees import EmployeeService


@pytest.fixture()
def chart_service(sample_db_file: Path) -> ChartService:
    """ChartService с тестовой БД."""
    with patch("bot.services.employees.settings") as mock_settings:
        mock_settings.db_path = str(sample_db_file)
        employees = EmployeeService()
        employees._db_path = sample_db_file
        return ChartService(employees)


class TestBuildChart:
    """Тесты генерации графиков."""

    async def test_salary_bar_chart_creates_file(
        self, chart_service: ChartService
    ) -> None:
        result = await chart_service.build_chart("bar", "salary_by_department")

        assert result is not None
        assert result.exists()
        assert result.suffix == ".png"
        # Чистим за собой
        result.unlink(missing_ok=True)

    async def test_salary_pie_chart_creates_file(
        self, chart_service: ChartService
    ) -> None:
        result = await chart_service.build_chart("pie", "salary_by_department")

        assert result is not None
        assert result.exists()
        result.unlink(missing_ok=True)

    async def test_employees_by_city_bar_chart(
        self, chart_service: ChartService
    ) -> None:
        result = await chart_service.build_chart("bar", "employees_by_city")

        assert result is not None
        assert result.exists()
        result.unlink(missing_ok=True)

    async def test_employees_by_city_pie_chart(
        self, chart_service: ChartService
    ) -> None:
        result = await chart_service.build_chart("pie", "employees_by_city")

        assert result is not None
        assert result.exists()
        result.unlink(missing_ok=True)

    async def test_unknown_metric_returns_none(
        self, chart_service: ChartService
    ) -> None:
        result = await chart_service.build_chart("bar", "unknown_metric")

        assert result is None

    async def test_chart_file_is_valid_png(
        self, chart_service: ChartService
    ) -> None:
        """Проверяет что файл — реальный PNG (по magic bytes)."""
        result = await chart_service.build_chart("bar", "salary_by_department")

        assert result is not None
        data = result.read_bytes()
        # PNG начинается с сигнатуры \x89PNG
        assert data[:4] == b"\x89PNG"
        result.unlink(missing_ok=True)
