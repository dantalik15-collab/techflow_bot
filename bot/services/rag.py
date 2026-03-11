import logging
import re
from pathlib import Path

import chromadb
from sentence_transformers import SentenceTransformer

from bot.config import settings
from bot.constants import (
    CHUNK_OVERLAP_TOKENS,
    CHUNK_SIZE_TOKENS,
    E5_PASSAGE_PREFIX,
    E5_QUERY_PREFIX,
    RAG_TOP_K,
    SECTION_SEPARATOR,
)

logger = logging.getLogger(__name__)

# Среднее кол-во символов на токен для русского текста (~2.5)
_CHARS_PER_TOKEN = 2.5


def _token_estimate(text: str) -> int:
    """Грубая оценка количества токенов по длине текста."""
    return int(len(text) / _CHARS_PER_TOKEN)


def _split_into_sections(text: str) -> list[dict[str, str]]:
    """Разбивает документ на секции по разделителям.

    Документ имеет структуру:
        -----
        1. ЗАГОЛОВОК
        -----
        Контент секции...

    После split по разделителю заголовок и контент попадают
    в соседние элементы списка.

    Returns:
        Список словарей с ключами 'title' и 'content'.
    """
    parts = re.split(
        rf"{re.escape(SECTION_SEPARATOR)}\s*\n?",
        text,
    )

    sections: list[dict[str, str]] = []
    current_title = ""

    for part in parts:
        part = part.strip()
        if not part or part.startswith("="):
            continue

        # Заголовок секции — строка вида "1. ОБЩАЯ ИНФОРМАЦИЯ О КОМПАНИИ"
        title_match = re.match(r"^\d+\.\s+(.+)$", part)
        if title_match:
            # Запоминаем заголовок, контент будет в следующем part
            current_title = title_match.group(1).strip()
        elif current_title:
            # Это контент для ранее найденного заголовка
            sections.append({"title": current_title, "content": part})
            current_title = ""
        else:
            # Контент без заголовка (преамбула документа и т.д.)
            sections.append({"title": "Общее", "content": part})

    return sections


def _split_section_into_chunks(
    title: str,
    content: str,
) -> list[dict[str, str]]:
    """Разбивает секцию на чанки с overlap если она слишком большая.

    Маленькие секции остаются как есть.
    """
    chunk_chars = int(CHUNK_SIZE_TOKENS * _CHARS_PER_TOKEN)
    overlap_chars = int(CHUNK_OVERLAP_TOKENS * _CHARS_PER_TOKEN)

    if _token_estimate(content) <= CHUNK_SIZE_TOKENS:
        return [{"title": title, "content": content}]

    chunks: list[dict[str, str]] = []
    # Разбиваем по абзацам чтобы не резать предложения
    paragraphs = [p.strip() for p in content.split("\n") if p.strip()]

    current_chunk = ""
    for paragraph in paragraphs:
        if current_chunk and len(current_chunk) + len(paragraph) > chunk_chars:
            chunks.append({"title": title, "content": current_chunk.strip()})
            # Overlap — берём хвост предыдущего чанка
            overlap_start = max(0, len(current_chunk) - overlap_chars)
            current_chunk = current_chunk[overlap_start:] + "\n" + paragraph
        else:
            current_chunk += "\n" + paragraph if current_chunk else paragraph

    if current_chunk.strip():
        chunks.append({"title": title, "content": current_chunk.strip()})

    return chunks


class RAGService:
    """Сервис для поиска по документации через ChromaDB."""

    def __init__(self) -> None:
        self._model: SentenceTransformer | None = None
        self._collection: chromadb.Collection | None = None

    def initialize(self) -> None:
        """Загружает модель, индексирует документацию при первом запуске."""
        logger.info("Инициализация RAG сервиса...")

        self._model = SentenceTransformer(settings.embedding_model)

        client = chromadb.PersistentClient(path=settings.chroma_path)
        self._collection = client.get_or_create_collection(
            name="techflow_docs",
            metadata={"hnsw:space": "cosine"},
        )

        # Индексируем только если коллекция пустая
        if self._collection.count() == 0:
            self._index_documents()
        else:
            logger.info(
                "Документы уже проиндексированы (%d чанков)",
                self._collection.count(),
            )

    def _index_documents(self) -> None:
        """Читает документацию, чанкирует и загружает в ChromaDB."""
        docs_path = Path(settings.docs_path)
        if not docs_path.exists():
            logger.error("Файл документации не найден: %s", docs_path)
            return

        text = docs_path.read_text(encoding="utf-8")
        sections = _split_into_sections(text)

        all_chunks: list[dict[str, str]] = []
        for section in sections:
            chunks = _split_section_into_chunks(section["title"], section["content"])
            all_chunks.extend(chunks)

        # Формируем тексты с заголовками для лучшего контекста
        documents = [
            f"Раздел: {chunk['title']}\n\n{chunk['content']}" for chunk in all_chunks
        ]
        # Добавляем префикс passage для e5
        texts_for_embedding = [f"{E5_PASSAGE_PREFIX}{doc}" for doc in documents]
        embeddings = self._model.encode(texts_for_embedding).tolist()

        ids = [f"chunk_{i}" for i in range(len(all_chunks))]
        metadatas = [{"title": chunk["title"]} for chunk in all_chunks]

        self._collection.add(
            ids=ids,
            embeddings=embeddings,
            documents=documents,
            metadatas=metadatas,
        )
        logger.info("Проиндексировано %d чанков документации", len(all_chunks))

    def search(self, query: str, top_k: int = RAG_TOP_K) -> str:
        """Поиск релевантных чанков по запросу.

        Args:
            query: Текст запроса пользователя.
            top_k: Количество результатов.

        Returns:
            Объединённый текст найденных чанков.
        """
        if not self._model or not self._collection:
            return "RAG сервис не инициализирован."

        query_embedding = self._model.encode(f"{E5_QUERY_PREFIX}{query}").tolist()

        results = self._collection.query(
            query_embeddings=[query_embedding],
            n_results=top_k,
        )

        if not results["documents"] or not results["documents"][0]:
            return "Информация не найдена в документации."

        found_docs = results["documents"][0]
        return "\n\n---\n\n".join(found_docs)
