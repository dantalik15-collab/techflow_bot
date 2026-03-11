import asyncio
import logging
import sys

from aiogram import Bot, Dispatcher

from bot.config import settings
from bot.handlers.message import router, setup_llm_service
from bot.services.charts import ChartService
from bot.services.employees import EmployeeService
from bot.services.llm import LLMService
from bot.services.rag import RAGService

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
    stream=sys.stdout,
)
logger = logging.getLogger(__name__)


async def main() -> None:
    logger.info("Запуск TechFlow Bot...")

    # Инициализация сервисов
    rag = RAGService()
    rag.initialize()

    employees = EmployeeService()
    charts = ChartService(employees)
    llm = LLMService(rag=rag, employees=employees, charts=charts)

    setup_llm_service(llm)

    # Запуск бота
    bot = Bot(token=settings.telegram_bot_token)
    dp = Dispatcher()
    dp.include_router(router)

    logger.info("Бот запущен и готов к работе")
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())
