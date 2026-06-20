# Task Manager API — Лабораторна робота 5 (Модульний моноліт)

## Структура

```
lab5/
├── modules/
│   ├── core/                      # Core bounded context
│   │   ├── domain/                # Бізнес-логіка (незмінна з лаби 2)
│   │   ├── application/
│   │   │   └── service.py         # Публічний фасад Core
│   │   ├── infrastructure/        # SQLite, auth, mapper
│   │   └── public_api.py          # Публічний контракт (DTO)
│   └── analytics/                 # Analytics bounded context
│       ├── domain/
│       │   └── models.py          # UserStats, TaskActivity (власні моделі)
│       ├── application/
│       │   └── service.py         # AnalyticsService + підписник на події
│       ├── infrastructure/
│       │   └── repository.py      # Власні таблиці в БД
│       ├── acl/
│       │   └── translator.py      # ACL: Core events → Analytics models
│       └── public_api.py          # UserStatsDTO, ActivityDTO
├── shared/
│   ├── events.py                  # Інтеграційні події між модулями
│   └── event_bus.py               # In-process EventBus
├── presentation/
│   └── main.py                    # Flask контролери
└── tests/
    └── test_modules.py            # 20 тестів
```

## Запуск

```cmd
cd lab5
python -m presentation.main
```

## Тестування

```cmd
python -m unittest tests/test_modules.py -v
```

**20 тестів, всі проходять.**

## Нові ендпоінти

```
GET /analytics/stats      — статистика користувача (eventual consistency)
GET /analytics/activity   — остання активність
```

## Ключові концепції

- **Strong consistency** — в межах Core (транзакція SQLite)
- **Eventual consistency** — між Core і Analytics (асинхронні події)
- **ACL** — `translator.py` транслює зовнішні події у внутрішні моделі Analytics
- **Публічний контракт** — модулі спілкуються тільки через `public_api.py` і `shared/events.py`
