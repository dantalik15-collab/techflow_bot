from pathlib import Path
from unittest.mock import patch

import pytest

from bot.services.rag import (
    RAGService,
    _split_into_sections,
    _split_section_into_chunks,
)


class TestSplitIntoSections:
    """Тесты разбиения документа на секции."""

    def test_splits_document_into_correct_number_of_sections(
        self, sample_docs_file: Path
    ) -> None:
        text = sample_docs_file.read_text(encoding="utf-8")

        sections = _split_into_sections(text)

        assert len(sections) == 3

    def test_extracts_section_titles(self, sample_docs_file: Path) -> None:
        text = sample_docs_file.read_text(encoding="utf-8")

        sections = _split_into_sections(text)
        titles = [s["title"] for s in sections]

        assert "ОБЩАЯ ИНФОРМАЦИЯ О КОМПАНИИ" in titles
        assert "ПОЛИТИКА ОТПУСКОВ" in titles
        assert "ПРАВИЛА ПЕРЕРАБОТОК" in titles

    def test_sections_contain_content(self, sample_docs_file: Path) -> None:
        text = sample_docs_file.read_text(encoding="utf-8")

        sections = _split_into_sections(text)

        for section in sections:
            assert section["content"].strip() != ""

    def test_empty_document_returns_empty_list(self) -> None:
        sections = _split_into_sections("")

        assert sections == []

    def test_document_without_sections_returns_general(self) -> None:
        """Текст без разделителей попадает в секцию 'Общее'."""
        text = "Просто какой-то текст без структуры."

        sections = _split_into_sections(text)

        assert len(sections) == 1
        assert sections[0]["title"] == "Общее"


class TestSplitSectionIntoChunks:
    """Тесты разбиения секции на чанки с overlap."""

    def test_small_section_stays_as_single_chunk(self) -> None:
        content = "Короткий текст секции."

        chunks = _split_section_into_chunks("Тест", content)

        assert len(chunks) == 1
        assert chunks[0]["title"] == "Тест"
        assert chunks[0]["content"] == content

    def test_large_section_splits_into_multiple_chunks(self) -> None:
        # Генерируем текст больше 600 токенов (~1500 символов для русского)
        paragraphs = [f"Параграф номер {i}. " * 20 for i in range(10)]
        content = "\n".join(paragraphs)

        chunks = _split_section_into_chunks("Большая секция", content)

        assert len(chunks) > 1
        # Все чанки должны иметь одинаковый заголовок
        for chunk in chunks:
            assert chunk["title"] == "Большая секция"

    def test_chunks_preserve_title(self) -> None:
        content = "Некоторый контент."

        chunks = _split_section_into_chunks("Мой заголовок", content)

        assert all(c["title"] == "Мой заголовок" for c in chunks)


class TestRAGService:
    """Тесты RAG сервиса — индексация и поиск."""

    def test_initialize_indexes_documents(
        self, sample_docs_file: Path, tmp_path: Path
    ) -> None:
        """Проверяет что при инициализации документы индексируются."""
        chroma_path = str(tmp_path / "chroma_test")

        with (
            patch("bot.services.rag.settings") as mock_settings,
            patch("bot.services.rag.SentenceTransformer") as mock_st,
        ):
            mock_settings.embedding_model = "test-model"
            mock_settings.chroma_path = chroma_path
            mock_settings.docs_path = str(sample_docs_file)

            # Мокаем encode чтобы возвращал вектора правильной размерности.
            # Кол-во векторов должно совпадать с кол-вом чанков
            import numpy as np

            mock_model = mock_st.return_value
            mock_model.encode.side_effect = lambda texts: np.random.rand(
                len(texts), 384
            )

            service = RAGService()
            service.initialize()

            # Модель должна быть вызвана для кодирования чанков
            assert mock_model.encode.called

    def test_search_returns_string(
        self, sample_docs_file: Path, tmp_path: Path
    ) -> None:
        """Поиск возвращает строку с результатами."""
        chroma_path = str(tmp_path / "chroma_search")

        with (
            patch("bot.services.rag.settings") as mock_settings,
            patch("bot.services.rag.SentenceTransformer") as mock_st,
        ):
            mock_settings.embedding_model = "test-model"
            mock_settings.chroma_path = chroma_path
            mock_settings.docs_path = str(sample_docs_file)

            import numpy as np

            mock_model = mock_st.return_value
            call_count = 0

            def _mock_encode(texts):
                nonlocal call_count
                call_count += 1
                if isinstance(texts, str):
                    # Поисковый запрос — одна строка
                    return np.random.rand(384)
                # Индексация — массив текстов
                return np.random.rand(len(texts), 384)

            mock_model.encode.side_effect = _mock_encode

            service = RAGService()
            service.initialize()
            result = service.search("отпуск")

            assert isinstance(result, str)
            assert len(result) > 0

    def test_search_without_init_returns_error_message(self) -> None:
        service = RAGService()

        result = service.search("тест")

        assert "не инициализирован" in result
