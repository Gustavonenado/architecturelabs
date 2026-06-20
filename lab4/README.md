# Task Manager API — Лабораторна робота 4

Асинхронна та синхронна комунікація між компонентами.

## Нові модулі

```
lab4/
├── audit/
│   └── audit_log.py       # IAuditLog, SqliteAuditLog, InMemoryAuditLog, FailingAuditLog
├── events/
│   ├── domain_events.py   # TaskCreated, TaskCompleted, TaskDeleted, TaskUpdated
│   └── event_bus.py       # In-process EventBus (async через threading)
├── application/commands/
│   └── handlers.py        # *Sync і *Async варіанти handlers + AuditEventSubscriber
└── tests/
    ├── test_communication.py  # Тести синхронного і асинхронного підходів
    └── test_integration.py    # Інтеграційні тести через HTTP
```

## Запуск

```cmd
# Асинхронний режим (default)
python main.py

# Синхронний режим
set COMM_MODE=sync
python main.py
```

## Тестування

```cmd
python -m unittest test_communication.py -v
python -m unittest test_integration.py -v
```

Всього: **22 тести, всі проходять**.

## Як працює

**Синхронний:** `CreateTaskHandlerSync` → зберігає в БД → одразу викликає `audit_log.record()`

**Асинхронний:** `CreateTaskHandlerAsync` → зберігає в БД → публікує `TaskCreated` в EventBus → повертає відповідь → в окремому потоці `AuditEventSubscriber.on_task_created()` записує в аудит
