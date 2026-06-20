# Task Manager API — Лабораторна робота 3 (CQS)

Рефакторинг лаби 2: розділення команд (запис) та запитів (читання).

## Структура

```
lab3/
├── domain/                        # Незмінний з лаби 2
├── application/
│   ├── commands/
│   │   ├── commands.py            # Command об'єкти (наміри змінити стан)
│   │   └── handlers.py            # CommandHandlers (один на команду)
│   └── queries/
│       ├── queries.py             # Query об'єкти + Read Models
│       └── handlers.py            # QueryHandlers (читають напряму з БД)
├── infrastructure/                # Незмінний з лаби 2
├── presentation/
│   └── main.py                    # Тонкі контролери: HTTP → Command/Query
└── tests/
    ├── test_commands.py           # Юніт-тести команд (без БД)
    └── test_queries.py            # Інтеграційні тести запитів (з БД)
```

## Запуск

```cmd
cd lab3
python -m presentation.main
```

## Тестування

```cmd
python -m unittest tests/test_commands.py -v
python -m unittest tests/test_queries.py -v
```

Всього: **41 тест, всі проходять**.

## Ключова різниця від лаби 2

| | Лаба 2 | Лаба 3 |
|---|---|---|
| Читання | UseCase → Domain → Repository | QueryHandler → SQL напряму |
| Запис | UseCase → Domain → Repository | CommandHandler → Domain → Repository |
| Модель відповіді | TaskResponseDTO | TaskReadModel (з `is_done`) |
| Фільтрація | Немає | `GET /tasks?status=done` |
