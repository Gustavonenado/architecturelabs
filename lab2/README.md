# Task Manager API — Лабораторна робота 2

Рефакторинг лаби 1 у шарову архітектуру.  
**Стек:** Python 3 · Flask · SQLite

---

## Структура проєкту

```
lab2/
├── domain/                  # Бізнес-логіка (нічого не імпортує)
│   ├── errors.py            # DomainError, ValidationError, NotFoundError, ConflictError
│   ├── value_objects.py     # Email, TaskTitle, Deadline
│   ├── entities.py          # User, Task (Rich Domain Model)
│   ├── repositories.py      # IUserRepository, ITaskRepository (інтерфейси)
│   └── factory.py           # UserFactory, TaskFactory
├── application/             # Use Cases + DTO
│   ├── dto.py
│   └── use_cases.py
├── infrastructure/          # SQLite, реалізації репозиторіїв, auth
│   ├── database.py
│   ├── mapper.py            # DB row ↔ Domain Entity
│   ├── repositories.py
│   └── auth.py
├── presentation/            # Flask контролери
│   └── main.py
├── tests/
│   ├── test_domain.py       # Юніт-тести домену (без БД, без Flask)
│   ├── test_application.py  # Юніт-тести use cases (без БД)
│   └── test_integration.py  # Інтеграційні тести (повний цикл)
└── docs/
    └── analysis/
        └── lab2.md
```

## Запуск

```cmd
cd lab2
python -m presentation.main
```

## Тестування

```cmd
python -m unittest tests/test_domain.py -v
python -m unittest tests/test_application.py -v
python -m unittest tests/test_integration.py -v
```

Всього: **58 тестів, всі проходять**.

## Правило залежностей

```
Presentation → Application → Domain ← Infrastructure
```

Домен не імпортує нічого з інших шарів.
