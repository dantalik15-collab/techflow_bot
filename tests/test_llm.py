import json
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from bot.services.charts import ChartService
from bot.services.employees import EmployeeService
from bot.services.llm import LLMService
from bot.services.rag import RAGService


def _make_response(content: str = "", tool_calls: list | None = None):
    """Создаёт мок ответа от OpenAI API."""
    message = MagicMock()
    message.content = content
    message.tool_calls = tool_calls
    choice = MagicMock()
    choice.message = message
    response = MagicMock()
    response.choices = [choice]
    return response


def _make_tool_call(call_id: str, name: str, arguments: dict):
    """Создаёт мок tool call."""
    tool_call = MagicMock()
    tool_call.id = call_id
    tool_call.function.name = name
    tool_call.function.arguments = json.dumps(arguments)
    return tool_call


@pytest.fixture()
def llm_service() -> LLMService:
    """LLM сервис с замоканными зависимостями."""
    rag = MagicMock(spec=RAGService)
    rag.search.return_value = "TechFlow Inc. основана в 2018 году."

    employees = AsyncMock(spec=EmployeeService)
    employees.get_employee_info.return_value = (
        "👤 Иван Петров\n  Отпуск: 10/42 (осталось 32)"
    )
    employees.list_employees.return_value = "Найдено сотрудников: 3"

    charts = AsyncMock(spec=ChartService)
    charts.build_chart.return_value = Path("/tmp/test_chart.png")

    with patch("bot.services.llm.settings") as mock_settings:
        mock_settings.openrouter_api_key = "test-key"
        mock_settings.openrouter_model = "test-model"
        service = LLMService(rag=rag, employees=employees, charts=charts)

    return service


class TestProcessMessage:
    """Тесты обработки сообщений."""

    async def test_direct_answer_without_tools(
        self, llm_service: LLMService
    ) -> None:
        """Модель отвечает напрямую без вызова tools."""
        llm_service._client = AsyncMock()
        llm_service._client.chat.completions.create.return_value = (
            _make_response(content="Привет! Чем могу помочь?")
        )

        answer, chart_path = await llm_service.process_message("Привет")

        assert answer == "Привет! Чем могу помочь?"
        assert chart_path is None

    async def test_rag_tool_call(self, llm_service: LLMService) -> None:
        """Модель вызывает RAG поиск."""
        tool_call = _make_tool_call(
            "call_1", "search_documentation", {"query": "год основания"}
        )

        llm_service._client = AsyncMock()
        llm_service._client.chat.completions.create.side_effect = [
            # Первый запрос — модель вызывает tool
            _make_response(tool_calls=[tool_call]),
            # Второй запрос — модель формирует ответ
            _make_response(content="Компания основана в 2018 году."),
        ]

        answer, chart_path = await llm_service.process_message(
            "Когда основана компания?"
        )

        assert "2018" in answer
        assert chart_path is None
        llm_service._rag.search.assert_called_once_with("год основания")

    async def test_employee_tool_call(
        self, llm_service: LLMService
    ) -> None:
        """Модель вызывает поиск сотрудника."""
        tool_call = _make_tool_call(
            "call_1", "get_employee_info", {"name": "Иван"}
        )

        llm_service._client = AsyncMock()
        llm_service._client.chat.completions.create.side_effect = [
            _make_response(tool_calls=[tool_call]),
            _make_response(content="У Ивана осталось 32 дня отпуска."),
        ]

        answer, _ = await llm_service.process_message(
            "Сколько отпуска у Ивана?"
        )

        assert "32" in answer
        llm_service._employees.get_employee_info.assert_called_once_with(
            "Иван"
        )

    async def test_parallel_tool_calls(
        self, llm_service: LLMService
    ) -> None:
        """Модель вызывает два tools одновременно."""
        tool_calls = [
            _make_tool_call(
                "call_1", "get_employee_info", {"name": "Иван"}
            ),
            _make_tool_call(
                "call_2", "search_documentation", {"query": "переработки"}
            ),
        ]

        llm_service._client = AsyncMock()
        llm_service._client.chat.completions.create.side_effect = [
            _make_response(tool_calls=tool_calls),
            _make_response(
                content="У Ивана 32 дня. Переработки до 20 часов в месяц."
            ),
        ]

        answer, _ = await llm_service.process_message(
            "Отпуск Ивана и правила переработок?"
        )

        assert "32" in answer
        assert "20" in answer
        llm_service._employees.get_employee_info.assert_called_once()
        llm_service._rag.search.assert_called_once()

    async def test_chart_tool_call_returns_path(
        self, llm_service: LLMService
    ) -> None:
        """Модель вызывает построение графика."""
        tool_call = _make_tool_call(
            "call_1",
            "build_chart",
            {"chart_type": "bar", "metric": "salary_by_department"},
        )

        llm_service._client = AsyncMock()
        llm_service._client.chat.completions.create.side_effect = [
            _make_response(tool_calls=[tool_call]),
            _make_response(content="График построен."),
        ]

        answer, chart_path = await llm_service.process_message(
            "Покажи зарплаты по отделам"
        )

        assert chart_path is not None
        assert chart_path == Path("/tmp/test_chart.png")

    async def test_unknown_tool_handled_gracefully(
        self, llm_service: LLMService
    ) -> None:
        """Неизвестный tool не роняет бота."""
        tool_call = _make_tool_call(
            "call_1", "unknown_function", {"param": "value"}
        )

        llm_service._client = AsyncMock()
        llm_service._client.chat.completions.create.side_effect = [
            _make_response(tool_calls=[tool_call]),
            _make_response(content="Не удалось выполнить операцию."),
        ]

        answer, chart_path = await llm_service.process_message("что-то")

        # Бот не упал, вернул ответ
        assert isinstance(answer, str)
        assert chart_path is None

    async def test_empty_response_fallback(
        self, llm_service: LLMService
    ) -> None:
        """Пустой ответ модели заменяется fallback сообщением."""
        llm_service._client = AsyncMock()
        llm_service._client.chat.completions.create.return_value = (
            _make_response(content=None)
        )

        answer, _ = await llm_service.process_message("тест")

        assert answer == "Не удалось получить ответ."
