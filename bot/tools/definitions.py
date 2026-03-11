TOOLS: list[dict] = [
    {
        "type": "function",
        "function": {
            "name": "search_documentation",
            "description": (
                "Поиск информации по внутренней документации компании TechFlow Inc. "
                "Используй для вопросов о политике компании, правилах, "
                "отпусках, переработках, зарплатах, дресс-коде, обучении и т.д."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "query": {
                        "type": "string",
                        "description": "Поисковый запрос по документации",
                    }
                },
                "required": ["query"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_employee_info",
            "description": (
                "Получить информацию о конкретном сотруднике по имени или фамилии. "
                "Возвращает должность, отдел, зарплату, остаток отпуска и т.д."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "name": {
                        "type": "string",
                        "description": "Имя, фамилия или полное имя сотрудника",
                    }
                },
                "required": ["name"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "list_employees",
            "description": (
                "Получить список сотрудников с возможностью фильтрации "
                "по отделу и/или городу."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "department": {
                        "type": "string",
                        "description": (
                            "Фильтр по отделу (Backend, Frontend, AI, QA, "
                            "Product, Design, Infrastructure, HR, Marketing)"
                        ),
                    },
                    "city": {
                        "type": "string",
                        "description": "Фильтр по городу (Рига, Москва, Таллин, Вильнюс)",
                    },
                },
                "required": [],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "build_chart",
            "description": (
                "Построить график на основе данных о сотрудниках. "
                "Доступные метрики: salary_by_department (зарплаты по отделам), "
                "employees_by_city (количество сотрудников по городам)."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "chart_type": {
                        "type": "string",
                        "enum": ["bar", "pie"],
                        "description": "Тип графика: bar (столбчатый) или pie (круговой)",
                    },
                    "metric": {
                        "type": "string",
                        "enum": ["salary_by_department", "employees_by_city"],
                        "description": "Какую метрику визуализировать",
                    },
                },
                "required": ["chart_type", "metric"],
            },
        },
    },
]
