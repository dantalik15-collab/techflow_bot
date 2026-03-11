import logging
from pathlib import Path

from aiogram import Router
from aiogram.filters import CommandStart
from aiogram.types import BufferedInputFile, Message

from bot.services.llm import LLMService

logger = logging.getLogger(__name__)

router = Router()

# Будет инициализирован при старте бота
llm_service: LLMService | None = None


def setup_llm_service(service: LLMService) -> None:
    """Устанавливает LLM сервис для обработчиков."""
    global llm_service  # noqa: PLW0603
    llm_service = service


@router.message(CommandStart())
async def handle_start(message: Message) -> None:
    await message.answer(
        "👋 Привет! Я бот компании TechFlow Inc.\n\n"
        "Я могу:\n"
        "• Отвечать на вопросы по документации компании\n"
        "• Находить информацию о сотрудниках\n"
        "• Строить графики по данным компании\n\n"
        "Просто напиши свой вопрос!"
    )


@router.message()
async def handle_message(message: Message) -> None:
    if not message.text or not llm_service:
        return

    await message.chat.do("typing")

    try:
        answer, chart_path = await llm_service.process_message(message.text)

        # Отправляем текстовый ответ
        await message.answer(answer)

        # Если есть график — отправляем как фото
        if chart_path and chart_path.exists():
            photo_data = chart_path.read_bytes()
            photo = BufferedInputFile(photo_data, filename="chart.png")
            await message.answer_photo(photo)
            # Удаляем временный файл
            chart_path.unlink(missing_ok=True)

    except Exception:
        logger.exception("Ошибка при обработке сообщения")
        await message.answer(
            "Произошла ошибка при обработке запроса. Попробуйте ещё раз."
        )
