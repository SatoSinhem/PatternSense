# PatternSense

Интерактивный справочник паттернов проектирования в киберпанк-стилистике.
Каталог из 18 паттернов с примерами на Python, тесты с проверкой на сервере,
dashboard с прогрессом обучения и страница **Architecture**, на которой видно,
как паттерны применяются внутри самого приложения.

![stack](https://img.shields.io/badge/Python-3.11%2B-05d9e8) ![stack](https://img.shields.io/badge/FastAPI-SQLAlchemy%20%2B%20SQLite-ff2a6d) ![stack](https://img.shields.io/badge/frontend-HTML%20%2F%20CSS%20%2F%20JS-b026ff)

## Возможности

- **Каталог** — 18 паттернов трёх категорий (порождающие, структурные, поведенческие):
  описание, случаи применения, пример кода на Python и пример из жизни.
  Поиск в трёх режимах (по всему тексту, по названию, с опечатками),
  фильтры по категории и по статусу изучения, случайный паттерн.
- **Тесты** — тест по конкретному паттерну или смешанный тест по категории.
  Правильные ответы не отправляются в браузер: ответы проверяет сервер.
  После теста — разбор каждого вопроса с объяснением.
- **Dashboard** — изученные и освоенные паттерны, прогресс по категориям,
  история и график результатов, журнал активности, рекомендация следующего шага.
- **Architecture** — схема слоёв приложения и пять применённых паттернов
  с реальными фрагментами кода, которые сервер читает из исходников.
- **REST API** со Swagger-документацией.

Регистрации нет: браузер один раз генерирует случайный UUID, хранит его в
`localStorage` и передаёт в заголовке `X-Client-Id`. По нему сервер хранит
прогресс конкретного пользователя.

## Запуск

Нужен Python 3.11 или новее.

```bash
cd backend
python -m venv .venv
```

Активировать окружение — Linux / macOS:

```bash
source .venv/bin/activate
```

Windows (PowerShell):

```powershell
.venv\Scripts\Activate.ps1
```

Установить зависимости и запустить сервер:

```bash
pip install -r requirements.txt
uvicorn app.main:app --reload
```

После запуска:

| Адрес | Что там |
|---|---|
| http://127.0.0.1:8000/ | сайт |
| http://127.0.0.1:8000/docs | Swagger UI |
| http://127.0.0.1:8000/redoc | ReDoc |

При первом запуске создаётся база `backend/patternsense.db`, и в неё
загружается каталог из `backend/app/seed/patterns.json`. Пересоздать базу с нуля:

```bash
python -m app.seed.loader --reset
```

> Сайт нужно открывать через сервер, а не двойным кликом по `index.html`:
> фронтенд обращается к API по относительному адресу `/api`.

### Настройки (переменные окружения)

| Переменная | По умолчанию | Назначение |
|---|---|---|
| `PATTERNSENSE_DB_URL` | `sqlite:///backend/patternsense.db` | строка подключения SQLAlchemy |
| `PATTERNSENSE_PASS_THRESHOLD` | `0.7` | доля правильных ответов для прохождения теста |
| `PATTERNSENSE_QUIZ_SIZE` | `5` | размер теста по умолчанию |
| `PATTERNSENSE_CORS_ORIGINS` | `*` | разрешённые источники CORS через запятую |
| `PATTERNSENSE_FRONTEND_DIR` | `frontend/` | папка со статическим фронтендом |

## Тесты

```bash
cd backend
pytest
```

68 тестов: все эндпоинты (включая ошибки валидации) и каждый применённый
паттерн отдельно — Singleton (в том числе потокобезопасность), фабрики,
стратегии поиска, репозитории и слушатели событий.

## Структура проекта

```
PatternSense/
├── backend/
│   ├── app/
│   │   ├── main.py              # создание FastAPI-приложения, обработчики ошибок, статика
│   │   ├── config.py            # Settings — Singleton
│   │   ├── database.py          # engine, сессии, Base
│   │   ├── models.py            # ORM-модели (наследование по категориям)
│   │   ├── schemas.py           # Pydantic-схемы: валидация входа и формат ответов
│   │   ├── repositories.py      # Repository
│   │   ├── factories.py         # Factory Method
│   │   ├── strategies.py        # Strategy
│   │   ├── events.py            # Observer: EventBus и слушатели
│   │   ├── exceptions.py        # доменные ошибки
│   │   ├── dependencies.py      # сборка сервисов через Depends()
│   │   ├── routers/             # HTTP-слой: patterns, quiz, progress, architecture
│   │   ├── services/            # бизнес-логика (use cases)
│   │   └── seed/                # patterns.json и загрузчик
│   ├── tests/
│   ├── requirements.txt
│   └── pytest.ini
└── frontend/
    ├── index.html
    ├── css/style.css
    └── js/
        ├── main.js              # hash-роутер и общий UI
        ├── api.js               # клиент REST API
        ├── utils.js             # экранирование, подсветка Python, хелперы
        ├── particles.js         # фон «цифровой дождь»
        └── views/               # catalog, quiz, dashboard, architecture
```

## Архитектура

```
 Браузер (HTML/CSS/JS, hash-роутер)
        │  fetch /api/*  +  X-Client-Id
        ▼
 Routers (FastAPI)  ── валидация Pydantic, коды ошибок, Swagger
        │  Depends()
        ▼
 Services ───────────── publish(event) ──►  EventBus (Observer)
   PatternService ─► PatternFinder + стратегии (Strategy)   ├─ ProgressListener
   QuizService                                              └─ ActivityLogListener
   ProgressService / DashboardService
        │
        ▼
 Repositories (Repository)
        │  SQLAlchemy ORM
        ▼
 SQLite  ◄── seed: patterns.json → PatternCreator (Factory Method)

 Settings (Singleton) — общая конфигурация для всех слоёв
```

Каждый слой зависит только от слоя ниже. Роутеры не содержат логики: они
проверяют входные данные и вызывают сервис. Сервисы не знают про SQL и HTTP.
Репозитории не знают про бизнес-правила. Один запрос — одна сессия БД, общая
для всех репозиториев и слушателей событий. Поэтому результат теста и
обновление прогресса сохраняются одной транзакцией.

### REST API

| Метод | Путь | Описание |
|---|---|---|
| GET | `/api/patterns?q=&mode=&category=&status=` | список, поиск и фильтрация |
| GET | `/api/patterns/categories` | категории и количество паттернов |
| GET | `/api/patterns/{slug}` | полная информация о паттерне |
| GET | `/api/quiz?pattern=&category=&size=` | сгенерировать тест (без правильных ответов) |
| POST | `/api/quiz/submit` | отправить ответы, получить проверенный результат |
| GET | `/api/progress` | прогресс пользователя |
| POST | `/api/progress/{slug}` | отметить паттерн изученным (идемпотентно) |
| DELETE | `/api/progress` | сбросить прогресс и историю |
| GET | `/api/dashboard` | статистика для dashboard |
| GET | `/api/architecture` | применённые паттерны с фрагментами кода |
| GET | `/api/health` | проверка работы сервера |

Все ошибки возвращаются в одном формате `{"detail": "..."}`: 400 — неверные
данные (например, вопрос не относится к выбранному паттерну), 404 — объект не
найден, 422 — не прошла валидация схемы. Для 422 дополнительно возвращается
список `errors`.

## Паттерны, применённые в коде

### Singleton — `backend/app/config.py`

**Проблема.** URL базы, порог прохождения теста и CORS нужны роутерам,
сервисам и слушателям событий. Если каждый модуль создаст свой объект настроек,
значения могут разойтись.
**Решение.** Метакласс `SingletonMeta` хранит единственный экземпляр
`Settings` и возвращает его при каждом вызове `Settings()`. Первое создание
защищено блокировкой с двойной проверкой: uvicorn обрабатывает запросы в
нескольких потоках. Для тестов есть `Settings.reset()`.
**Где используется.** `get_settings()` в `database.py`, в `Depends()` сервисов
и в событии `QuizCompleted.passed`.

### Factory Method — `backend/app/factories.py`

**Проблема.** Каждая категория — отдельный ORM-класс (`CreationalPattern`,
`StructuralPattern`, `BehavioralPattern`, single-table inheritance). Загрузчику
нужно создать нужный класс по строке `"category"` из JSON.
**Решение.** Абстрактный `PatternCreator.create()` содержит общий алгоритм:
проверку обязательных полей, нормализацию и создание вопросов. Подклассы
переопределяют только фабричный метод `make_pattern()`. Выбор создателя —
словарь `CREATORS`.
**Результат.** Метаданные категории (подпись, цвет, назначение) живут в
классах-моделях, а не дублируются во фронтенде. Новая категория — это новая
модель и новый создатель, загрузчик не меняется (Open/Closed).

### Strategy — `backend/app/strategies.py`

**Проблема.** Три режима поиска и несколько фильтров. Цепочка
`if mode == ...` в сервисе росла бы с каждым новым режимом.
**Решение.** `SearchStrategy` (`NameSearch`, `FullTextSearch`, `FuzzySearch`
на основе `difflib`) и `FilterStrategy` (`CategoryFilter`, `StatusFilter`) —
взаимозаменяемые классы с общим интерфейсом. Контекст `PatternFinder`
применяет фильтры и стратегию, не зная их реализации. Сервис выбирает
стратегию по параметру `mode` из словаря `SEARCH_STRATEGIES`.

### Repository — `backend/app/repositories.py`

**Проблема.** SQL-запросы внутри сервисов смешивают бизнес-логику с деталями
хранения и затрудняют тестирование.
**Решение.** Generic-класс `SqlAlchemyRepository[T]` даёт общие операции,
а конкретные репозитории — методы уровня предметной области: `list_all()`,
`get_by_slug()`, `get_or_create()`, `pick_random()`. Сервисы зависят от
понятного интерфейса (Dependency Inversion). В тестах репозитории работают с
in-memory SQLite.

### Observer — `backend/app/events.py`

**Проблема.** После теста нужно сохранить лучший результат, отметить паттерн
освоенным и записать событие в журнал. Если всё это делает `QuizService`,
он отвечает за слишком многое и меняется при каждой новой реакции.
**Решение.** `EventBus` (субъект) хранит подписчиков по типу события.
`QuizService` только проверяет ответы, сохраняет результат и публикует
`QuizCompleted`. Подписчики реагируют независимо:
- `ProgressListener` обновляет `best_score`. Если тест пройден, ставит
  `mastered_at` и публикует `PatternMastered`.
- `ActivityLogListener` пишет журнал для dashboard: `PatternStudied`,
  `QuizCompleted`, `PatternMastered`. По событию `ProgressReset` очищает журнал.

Шина собирается на каждый запрос (`build_event_bus`) с той же сессией БД,
поэтому все изменения попадают в одну транзакцию.

### SOLID в проекте

- **S** — роутер, сервис, репозиторий и слушатель отвечают каждый за одно.
- **O** — новые стратегии поиска, категории и реакции на события добавляются
  новыми классами без правки существующих.
- **L** — любая `SearchStrategy` или `FilterStrategy` подставляется в
  `PatternFinder`. Любой подкласс `Pattern` обрабатывается одинаково.
- **I** — интерфейсы стратегий и слушателей состоят из одного метода.
- **D** — сервисы получают репозитории, шину и настройки через конструктор.
  Связывание происходит в `dependencies.py`.

## Каталог паттернов

| Порождающие | Структурные | Поведенческие |
|---|---|---|
| Singleton | Adapter | Observer |
| Factory Method | Decorator | Strategy |
| Abstract Factory | Facade | Command |
| Builder | Proxy | State |
| Prototype | Composite | Iterator |
| | | Chain of Responsibility |
| | | Template Method |
| | | Mediator |

К каждому паттерну есть 3 вопроса для теста. Данные хранятся в
`backend/app/seed/patterns.json`.

## Сторонние компоненты

| Компонент | Лицензия |
|---|---|
| FastAPI, Starlette, Pydantic, uvicorn, httpx2 | MIT / BSD-3-Clause |
| SQLAlchemy | MIT |
| pytest | MIT |
| Шрифты Orbitron, Russo One, Exo 2, JetBrains Mono, Share Tech Mono (Google Fonts) | SIL Open Font License 1.1 |
| Swagger UI (подключается FastAPI с CDN) | Apache 2.0 |
