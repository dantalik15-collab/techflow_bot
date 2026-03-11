# RAG
CHUNK_SIZE_TOKENS = 600
CHUNK_OVERLAP_TOKENS = 100
RAG_TOP_K = 3

# Префиксы для multilingual-e5-small
E5_QUERY_PREFIX = "query: "
E5_PASSAGE_PREFIX = "passage: "

# Разделитель секций в документации
SECTION_SEPARATOR = "------------------------------------------------------------"

# Графики
CHART_DPI = 150
CHART_FIGSIZE = (10, 6)

# LLM
MAX_TOKENS = 1024
TEMPERATURE = 0.3

# Системный промпт для Groq
SYSTEM_PROMPT = (
    "Ты — внутренний ассистент компании TechFlow Inc. "
    "Отвечаешь на вопросы сотрудников, используя доступные инструменты. "
    "Если нужна информация из документации — используй search_documentation. "
    "Если нужна информация о сотрудниках — используй get_employee_info или list_employees. "
    "Если просят график — используй build_chart. "
    "Отвечай на русском языке, кратко и по делу. "
    "Если информация не найдена — честно скажи об этом."
)
