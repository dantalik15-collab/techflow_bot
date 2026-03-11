from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

BASE_DIR = Path(__file__).resolve().parent.parent


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=BASE_DIR / ".env",
        env_file_encoding="utf-8",
    )

    telegram_bot_token: str
    openrouter_api_key: str
    openrouter_model: str = "meta-llama/llama-3.3-70b-instruct:free"

    db_path: str = "bot/data/employees.db"
    docs_path: str = "bot/data/techflow_docs.txt"
    chroma_path: str = "bot/data/chroma_db"

    embedding_model: str = "intfloat/multilingual-e5-small"


settings = Settings()
