import logging
import tempfile
from pathlib import Path

import matplotlib
import matplotlib.pyplot as plt

from bot.constants import CHART_DPI, CHART_FIGSIZE
from bot.services.employees import EmployeeService

matplotlib.use("Agg")
# Поддержка кириллицы
matplotlib.rcParams["font.family"] = "DejaVu Sans"

logger = logging.getLogger(__name__)


class ChartService:
    """Генерация графиков на основе данных сотрудников."""

    def __init__(self, employee_service: EmployeeService) -> None:
        self._employees = employee_service

    async def build_chart(self, chart_type: str, metric: str) -> Path | None:
        """Строит график и сохраняет во временный файл.

        Args:
            chart_type: Тип графика (bar, pie).
            metric: Метрика (salary_by_department, employees_by_city).

        Returns:
            Путь к файлу с графиком или None при ошибке.
        """
        try:
            if metric == "salary_by_department":
                return await self._salary_by_department(chart_type)
            elif metric == "employees_by_city":
                return await self._employees_by_city(chart_type)
            else:
                logger.warning("Неизвестная метрика: %s", metric)
                return None
        except Exception:
            logger.exception("Ошибка при построении графика")
            return None

    async def _salary_by_department(self, chart_type: str) -> Path:
        """График зарплат по отделам."""
        data = await self._employees.get_salary_by_department()

        departments = list(data.keys())
        avg_salaries = [
            sum(salaries) / len(salaries) for salaries in data.values()
        ]

        fig, ax = plt.subplots(figsize=CHART_FIGSIZE)

        if chart_type == "pie":
            ax.pie(
                avg_salaries,
                labels=departments,
                autopct="%1.0f%%",
                startangle=140,
            )
            ax.set_title("Средняя зарплата по отделам")
        else:
            bars = ax.bar(departments, avg_salaries, color="#4A90D9")
            ax.set_title("Средняя зарплата по отделам (EUR)")
            ax.set_ylabel("EUR")
            ax.tick_params(axis="x", rotation=45)
            # Подписи значений над столбцами
            for bar, val in zip(bars, avg_salaries):
                ax.text(
                    bar.get_x() + bar.get_width() / 2,
                    bar.get_height() + 50,
                    f"{val:.0f}",
                    ha="center",
                    va="bottom",
                    fontsize=9,
                )

        fig.tight_layout()
        return self._save_figure(fig)

    async def _employees_by_city(self, chart_type: str) -> Path:
        """График количества сотрудников по городам."""
        data = await self._employees.get_count_by_city()

        cities = list(data.keys())
        counts = list(data.values())

        fig, ax = plt.subplots(figsize=CHART_FIGSIZE)

        if chart_type == "pie":
            ax.pie(
                counts,
                labels=cities,
                autopct="%1.0f%%",
                startangle=140,
            )
            ax.set_title("Сотрудники по городам")
        else:
            bars = ax.bar(cities, counts, color="#50B86C")
            ax.set_title("Количество сотрудников по городам")
            ax.set_ylabel("Человек")
            for bar, val in zip(bars, counts):
                ax.text(
                    bar.get_x() + bar.get_width() / 2,
                    bar.get_height() + 0.1,
                    str(val),
                    ha="center",
                    va="bottom",
                    fontsize=11,
                )

        fig.tight_layout()
        return self._save_figure(fig)

    @staticmethod
    def _save_figure(fig: plt.Figure) -> Path:
        """Сохраняет фигуру во временный PNG файл."""
        tmp = tempfile.NamedTemporaryFile(
            suffix=".png", delete=False, prefix="techflow_chart_"
        )
        fig.savefig(tmp.name, dpi=CHART_DPI, bbox_inches="tight")
        plt.close(fig)
        logger.info("График сохранён: %s", tmp.name)
        return Path(tmp.name)
