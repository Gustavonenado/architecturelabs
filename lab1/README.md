# Task Manager API — Лабораторна робота №1

Простий REST API для управління персональними завданнями.  
**Стек:** Python 3 · Flask · SQLite · JWT (власна реалізація)

---

## Структура проєкту

```
lab1/
├── app/
│   ├── main.py        # Flask-ендпоінти
│   ├── models.py      # Бізнес-логіка та інваріанти (без залежностей)
│   ├── database.py    # SQLite — ініціалізація та підключення
│   └── auth.py        # Хешування паролів + JWT (без зовнішніх бібліотек)
├── tests/
│   ├── test_unit.py          # Юніт-тести (тільки models.py та auth.py)
│   └── test_integration.py  # Інтеграційні тести (Flask test client)
├── docs/
│   └── use-cases.md   # Опис юзкейсів
├── requirements.txt
└── README.md
```

---

## Встановлення та запуск

### 1. Клонування

```bash
git clone <repo-url>
cd lab1
```

### 2. Залежності

```bash
pip install -r requirements.txt
```

### 3. Запуск сервера

```bash
python -m app.main
# або
flask --app app.main run
```

Сервер стартує на `http://localhost:5000`

---

## API

### Автентифікація

| Метод | URL | Опис |
|-------|-----|------|
| POST | `/auth/register` | Реєстрація |
| POST | `/auth/login` | Вхід, отримання JWT |

Захищені ендпоінти потребують заголовка:
```
Authorization: Bearer <token>
```

### Завдання (Tasks)

| Метод | URL | Опис |
|-------|-----|------|
| GET | `/tasks` | Список завдань |
| POST | `/tasks` | Створити завдання |
| GET | `/tasks/{id}` | Отримати завдання |
| PUT | `/tasks/{id}` | Оновити завдання |
| DELETE | `/tasks/{id}` | Видалити завдання |
| PATCH | `/tasks/{id}/complete` | Позначити як виконане |

### Приклад використання

```bash
# Реєстрація
curl -X POST http://localhost:5000/auth/register \
  -H "Content-Type: application/json" \
  -d '{"email": "user@example.com", "password": "secret123"}'

# Вхід
curl -X POST http://localhost:5000/auth/login \
  -H "Content-Type: application/json" \
  -d '{"email": "user@example.com", "password": "secret123"}'
# → {"access_token": "eyJ...", "token_type": "bearer"}

# Створення завдання
curl -X POST http://localhost:5000/tasks \
  -H "Authorization: Bearer eyJ..." \
  -H "Content-Type: application/json" \
  -d '{"title": "Написати лабораторну", "deadline": "2025-12-31T23:59:00"}'

# Список завдань
curl http://localhost:5000/tasks \
  -H "Authorization: Bearer eyJ..."

# Виконати завдання
curl -X PATCH http://localhost:5000/tasks/1/complete \
  -H "Authorization: Bearer eyJ..."
```

---

## Тестування

```bash
# Юніт-тести (без БД, без Flask)
python -m unittest tests/test_unit.py -v

# Інтеграційні тести
python -m unittest tests/test_integration.py -v

# Всі тести разом
python -m unittest discover -s tests -v
```

Результат: **49 тестів, всі проходять**.

---

## HTTP статус-коди

| Код | Коли |
|-----|------|
| 200 | Успішний запит |
| 201 | Ресурс створено |
| 204 | Видалення (без тіла) |
| 400 | Невалідні дані (порожня назва, минулий дедлайн тощо) |
| 401 | Відсутній або невалідний JWT |
| 404 | Ресурс не знайдено |
| 409 | Конфлікт (дублікат email, завдання вже виконане) |
