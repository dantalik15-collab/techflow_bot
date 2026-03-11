import json
import logging
from pathlib import Path

from openai import AsyncOpenAI

from bot.config import settings
from bot.constants import MAX_TOKENS, SYSTEM_PROMPT, TEMPERATURE
from bot.services.charts import ChartService
from bot.services.employees import EmployeeService
from bot.services.rag import RAGService
from bot.tools.definitions import TOOLS

logger = logging.getLogger(__name__)

OPENROUTER_BASE_URL = "https://openrouter.ai/api/v1"


class LLMService:
    """Сервис для общения с OpenRouter API и обработки tool calling."""

    def __init__(
        self,
        rag: RAGService,
        employees: EmployeeService,
        charts: ChartService,
    ) -> None:
        self._client = AsyncOpenAI(
            api_key=settings.openrouter_api_key,
            base_url=OPENROUTER_BASE_URL,
        )
        self._rag = rag
        self._employees = employees
        self._charts = charts

    async def process_message(self, user_message: str) -> tuple[str, Path | None]:
        """Обрабатывает сообщение пользователя через OpenRouter.

        Returns:
            Кортеж (текстовый ответ, путь к графику или None).
        """
        messages = [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": user_message},
        ]

        chart_path: Path | None = None

        # Первый запрос — модель решает какие tools вызвать
        response = await self._client.chat.completions.create(
            model=settings.openrouter_model,
            messages=messages,
            tools=TOOLS,
            tool_choice="auto",
            max_tokens=MAX_TOKENS,
            temperature=TEMPERATURE,
        )

        response_message = response.choices[0].message
        tool_calls = response_message.tool_calls

        # Если модель не вызвала tools — возвращаем ответ как есть
        if not tool_calls:
            return response_message.content or "Не удалось получить ответ.", None

        # Выполняем все вызванные tools
        messages.append(response_message)

        for tool_call in tool_calls:
            func_name = tool_call.function.name
            func_args = json.loads(tool_call.function.arguments)

            logger.info("Tool call: %s(%s)", func_name, func_args)

            result, path = await self._execute_tool(func_name, func_args)
            if path:
                chart_path = path

            messages.append(
                {
                    "tool_call_id": tool_call.id,
                    "role": "tool",
                    "name": func_name,
                    "content": result,
                }
            )

        # Второй запрос — модель формирует финальный ответ
        final_response = await self._client.chat.completions.create(
            model=settings.openrouter_model,
            messages=messages,
            max_tokens=MAX_TOKENS,
            temperature=TEMPERATURE,
        )

        answer = final_response.choices[0].message.content
        return answer or "Не удалось сформировать ответ.", chart_path

    async def _execute_tool(self, name: str, args: dict) -> tuple[str, Path | None]:
        """Выполняет вызов конкретного tool.

        Returns:
            Кортеж (текстовый результат, путь к графику или None).
        """
        try:
            match name:
                case "search_documentation":
                    result = self._rag.search(args["query"])
                    return result, None

                case "get_employee_info":
                    result = await self._employees.get_employee_info(args["name"])
                    return result, None

                case "list_employees":
                    result = await self._employees.list_employees(
                        department=args.get("department"),
                        city=args.get("city"),
                    )
                    return result, None

                case "build_chart":
                    chart_path = await self._charts.build_chart(
                        chart_type=args["chart_type"],
                        metric=args["metric"],
                    )
                    if chart_path:
                        return "График успешно построен.", chart_path
                    return "Не удалось построить график.", None

                case _:
                    logger.warning("Неизвестный tool: %s", name)
                    return f"Неизвестный инструмент: {name}", None

        except Exception:
            logger.exception("Ошибка при выполнении tool %s", name)
            return f"Ошибка при выполнении {name}.", None
