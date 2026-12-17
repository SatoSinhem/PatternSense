# PatternSense

Интерактивный справочник паттернов проектирования в киберпанк-стилистике.
Все **23 паттерна GoF** с примерами на Python, анализом плюсов и минусов,
тестами с проверкой на сервере, сравнением похожих паттернов, лабораторией
рефакторинга, практическими кейсами с UML-диаграммами и страницей
**Architecture**, на которой видно, как паттерны и принципы SOLID применяются
внутри самого приложения.

![stack](https://img.shields.io/badge/Python-3.11%2B-05d9e8) ![stack](https://img.shields.io/badge/FastAPI-SQLAlchemy%20%2B%20SQLite-ff2a6d) ![stack](https://img.shields.io/badge/frontend-HTML%20%2F%20CSS%20%2F%20JS-b026ff)

## Возможности

- **Каталог** — 23 паттерна GoF трёх категорий (5 порождающих, 7 структурных,
  11 поведенческих): описание, случаи применения, исполняемый пример кода на
  Python, пример из жизни, **плюсы, минусы, альтернативы и связанные паттерны**.
  Поиск в трёх режимах (по всему тексту, по названию, с опечатками), фильтры по
  категории и статусу изучения.
- **Сравнение паттернов** — 8 сравнений похожих паттернов (Strategy vs State,
  Adapter vs Decorator vs Proxy, Facade vs Mediator и др.): таблица критериев,
  плюсы и минусы, альтернативы, сценарии выбора в формате самопроверки и вывод.
- **Refactoring Lab** — 8 примеров «до → после»: архитектурная проблема,
  code smell, затронутые принципы SOLID, исполняемый код в обоих вариантах.
  Семь примеров взяты из истории самого PatternSense.
- **Практические кейсы** — 4 разбора (два из кода проекта, анализ модуля
  `logging` стандартной библиотеки Python, интеграция платёжных провайдеров):
  контекст, проблема, решение, UML-диаграмма классов, код, выводы.
- **Тесты** — по паттерну или смешанные по категории. Правильные ответы не
  отправляются в браузер: ответы проверяет сервер.
- **Dashboard** — прогресс по категориям, история результатов, журнал
  активности, рекомендация следующего шага.
- **Architecture** — схема слоёв, 7 применённых паттернов (Singleton, Factory
  Method, Strategy, Observer, Repository, **Facade, Adapter**) с реальным кодом,
  принципы ООП и SOLID на примерах из исходников и 8 архитектурных решений
  (ADR) с альтернативами.
- **Аккаунты** — регистрация и вход на сервере, пароли хранятся только в виде
  хеша PBKDF2-HMAC-SHA512, сессия — в HttpOnly-cookie, удаление аккаунта.
- **REST API** со Swagger-документацией.

## Запуск

Нужен Python 3.11 или новее.

```bash
cd backend
python -m venv env
```

Активировать окружение — Linux / macOS:

```bash
source env/bin/activate
```

Windows (cmd):

```bash
call env\Scripts\activate.bat
```

Установить зависимости и запустить сервер:

```bash
pip install -r requirements.txt
uvicorn app.main:app --reload
```

| Адрес | Что там |
|---|---|
| http://127.0.0.1:8000/ | сайт |
| http://127.0.0.1:8000/docs | Swagger UI |
| http://127.0.0.1:8000/redoc | ReDoc |

При запуске сервер создаёт недостающие таблицы и столбцы базы
`backend/patternsense.db` и синхронизирует каталог с
`backend/app/seed/patterns.json`: новые паттерны добавляются, изменённые
обновляются, прогресс пользователей сохраняется. Пересоздать базу с нуля:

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
| `PATTERNSENSE_PASSWORD_ITERATIONS` | `210000` | итерации PBKDF2-HMAC-SHA512 (рекомендация OWASP) |
| `PATTERNSENSE_SESSION_TTL_HOURS` | `168` | срок жизни сессии |
| `PATTERNSENSE_COOKIE_SECURE` | `0` | `1` — cookie только по HTTPS (обязательно при публикации) |

## Тесты

```bash
cd backend
pytest
```

166 тестов:

- все эндпоинты, включая ошибки валидации и коды 401/409/429;
- каждый применённый паттерн отдельно: Singleton (в том числе
  потокобезопасность), фабрики, стратегии, репозитории, слушатели событий,
  адаптер хеширования паролей, фасад аккаунтов;
- безопасность: пароль хранится только как хеш, токен сессии — как SHA-256,
  ограничение попыток входа, одинаковый ответ для неизвестного пользователя и
  неверного пароля, чужой прогресс закрыт без сессии, удаление аккаунта;
- каталог: все 23 названия GoF, **каждый пример кода запускается** в отдельном
  процессе, синхронизация каталога и миграция схемы;
- учебные материалы: валидация файлов, ссылки на существующие паттерны,
  покрытие всех принципов SOLID, **запуск всех примеров** рефакторинга и кейсов.

## Структура проекта

```
PatternSense/
├── backend/
│   ├── app/
│   │   ├── main.py                 # FastAPI-приложение, обработчики ошибок, статика
│   │   ├── config.py               # Settings — Singleton
│   │   ├── database.py             # engine, сессии, create_schema() — лёгкая миграция
│   │   ├── models.py               # ORM-модели: паттерны (наследование), прогресс, пользователи
│   │   ├── schemas.py              # Pydantic-схемы: валидация входа и формат ответов
│   │   ├── repositories.py         # Repository (SQLAlchemy)
│   │   ├── content_repository.py   # Repository над JSON-материалами
│   │   ├── factories.py            # Factory Method
│   │   ├── strategies.py           # Strategy
│   │   ├── events.py               # Observer: EventBus и слушатели
│   │   ├── security.py             # Adapter: PasswordHasher → hashlib; LoginThrottle
│   │   ├── exceptions.py           # доменные ошибки (400/401/404/409/429)
│   │   ├── dependencies.py         # сборка сервисов через Depends(), определение ученика
│   │   ├── routers/                # auth, patterns, quiz, progress, learn, architecture
│   │   ├── services/               # бизнес-логика; account_service.py — Facade
│   │   ├── content/                # comparisons.json, refactorings.json, cases.json
│   │   └── seed/                   # patterns.json и синхронизация каталога
│   ├── tests/
│   ├── requirements.txt
│   └── pytest.ini
└── frontend/
    ├── index.html
    ├── css/style.css
    └── js/
        ├── main.js                 # hash-роутер и общий UI
        ├── api.js                  # клиент REST API
        ├── auth.js                 # вход, регистрация, профиль (через API)
        ├── uml.js                  # отрисовка UML-диаграмм классов в SVG
        ├── utils.js                # экранирование, подсветка Python, хелперы
        ├── particles.js            # фон «цифровой дождь»
        └── views/                  # catalog, quiz, dashboard, architecture,
                                    # compare, refactoring, cases
```

## Архитектура

```
 Браузер (HTML/CSS/JS, hash-роутер)
        │  fetch /api/*  +  HttpOnly-cookie сессии  или  X-Client-Id гостя
        ▼
 Routers (FastAPI)  ── валидация Pydantic, коды ошибок, Swagger
        │  Depends()
        ▼
 Services ─────────────── publish(event) ──►  EventBus (Observer)
   AccountFacade (Facade) ─► PasswordHasher ◄─ Pbkdf2PasswordHasher (Adapter над hashlib)
   PatternService ─► PatternFinder + стратегии (Strategy)
   QuizService / ProgressService / DashboardService
        │
        ▼
 Repositories (Repository) ── ContentRepository ─► app/content/*.json
        │  SQLAlchemy ORM
        ▼
 SQLite  ◄── patterns.json → PatternCreator (Factory Method)

 Settings (Singleton) — общая конфигурация для всех слоёв
```

Каждый слой зависит только от слоя ниже. Роутеры не содержат логики: они
проверяют входные данные и вызывают сервис. Сервисы не знают про SQL и HTTP.
Репозитории не знают про бизнес-правила. Один запрос — одна сессия БД, общая
для всех репозиториев и слушателей событий, поэтому результат теста и
обновление прогресса сохраняются одной транзакцией.

### Паттерны в архитектуре — все три категории GoF

| Паттерн | Категория | Где | Зачем |
|---|---|---|---|
| Singleton | порождающий | `config.py` | одна конфигурация на процесс, потокобезопасно |
| Factory Method | порождающий | `factories.py` | ORM-класс категории создаётся без `if/elif` |
| Facade | структурный | `services/account_service.py` | один вход в подсистему аккаунтов |
| Adapter | структурный | `security.py` | `hashlib.pbkdf2_hmac` → интерфейс `PasswordHasher` |
| Strategy | поведенческий | `strategies.py` | взаимозаменяемые алгоритмы поиска и фильтры |
| Observer | поведенческий | `events.py` | реакции на завершение теста без связности |
| Repository | архитектурный (PoEAA) | `repositories.py`, `content_repository.py` | доступ к данным за интерфейсом |

Подробное описание с реальным кодом — на странице **Architecture** сайта.

### Почему именно Facade и Adapter

Структурные паттерны внедрены только там, где они решают настоящую задачу.
Раньше аккаунты хранились в `localStorage`: хеш пароля мог прочитать любой
скрипт на странице. Перенос авторизации на сервер затрагивает пять подсистем
(пользователи, сессии, хеширование, ограничение попыток, гостевой прогресс).
**Facade** `AccountFacade` даёт роутерам методы уровня сценария (`register`,
`login`, `logout`, `authenticate`, `delete_account`) и держит правила
безопасности в одном месте. **Adapter** `Pbkdf2PasswordHasher` приводит
низкоуровневую функцию стандартной библиотеки к интерфейсу `PasswordHasher`:
соль, формат хранения, параметры и сравнение за постоянное время скрыты, а
алгоритм можно заменить, не трогая фасад.

### Безопасность и персональные данные

- Пароль хранится только как `pbkdf2_sha512$210000$<соль>$<хеш>`: случайная соль
  16 байт, 210 000 итераций (OWASP), сравнение `hmac.compare_digest`.
  При усилении настроек хеш пересчитывается при следующем входе.
- Сессия — случайный токен 256 бит в cookie `HttpOnly; SameSite=Strict; Path=/api`
  (и `Secure` при `PATTERNSENSE_COOKIE_SECURE=1`). В базе хранится только SHA-256
  токена, поэтому утечка базы не даёт рабочих сессий.
- Не больше 5 неудачных попыток входа за 5 минут на пару «имя + адрес»
  (ответ 429 с `Retry-After`).
- Ответ на вход одинаков для неизвестного имени и неверного пароля (защита от
  перебора имён); время ответа выравнивается проверкой «пустого» хеша.
- Гость идентифицируется случайным UUID (`X-Client-Id`). После регистрации этот
  идентификатор переходит к аккаунту, и его прогресс без сессии больше не
  читается — знать идентификатор недостаточно.
- Минимизация данных: хранятся только имя пользователя и хеш пароля. Удаление
  аккаунта стирает пользователя, сессии, прогресс, результаты тестов и журнал
  (`DELETE /api/auth/me` с подтверждением паролем) — право субъекта на
  удаление по Закону РК № 94-V.

### REST API

| Метод | Путь | Описание |
|---|---|---|
| POST | `/api/auth/register` | регистрация (сохраняет гостевой прогресс), ставит cookie |
| POST | `/api/auth/login` | вход, ставит cookie |
| POST | `/api/auth/logout` | завершить сессию |
| GET | `/api/auth/me` | текущий пользователь или `null` |
| DELETE | `/api/auth/me` | удалить аккаунт и все данные (нужен пароль) |
| GET | `/api/patterns?q=&mode=&category=&status=` | список, поиск и фильтрация |
| GET | `/api/patterns/categories` | категории и количество паттернов |
| GET | `/api/patterns/{slug}` | полная информация о паттерне, включая анализ |
| GET | `/api/quiz?pattern=&category=&size=` | сгенерировать тест (без правильных ответов) |
| POST | `/api/quiz/submit` | отправить ответы, получить проверенный результат |
| GET | `/api/progress` | прогресс пользователя |
| POST | `/api/progress/{slug}` | отметить паттерн изученным (идемпотентно) |
| DELETE | `/api/progress` | сбросить прогресс и историю |
| GET | `/api/dashboard` | статистика для dashboard |
| GET | `/api/learn/comparisons` | сравнения паттернов |
| GET | `/api/learn/refactorings` | примеры рефакторинга «до → после» |
| GET | `/api/learn/cases` | практические кейсы с UML |
| GET | `/api/architecture` | применённые паттерны с фрагментами кода |
| GET | `/api/architecture/principles` | ООП и SOLID на коде проекта |
| GET | `/api/architecture/decisions` | архитектурные решения и альтернативы |
| GET | `/api/health` | проверка работы сервера |

Ошибки возвращаются в одном формате `{"detail": "..."}`: 400 — неверные данные,
401 — нужен вход, 404 — не найдено, 409 — имя занято, 422 — не прошла
валидация схемы (дополнительно список `errors`), 429 — слишком много попыток.

### SOLID и ООП в проекте

- **S** — роутер, сервис, репозиторий и слушатель отвечают каждый за одно;
  правила входа — только в `AccountFacade`.
- **O** — новые стратегии поиска, категории, реакции на события и алгоритмы
  хеширования добавляются новыми классами без правки существующих.
- **L** — любая `SearchStrategy`/`FilterStrategy` подставляется в
  `PatternFinder`; любой подкласс `Pattern` обрабатывается одинаково.
- **I** — узкие интерфейсы: `PasswordHasher` (3 метода), стратегии (по одному).
- **D** — сервисы получают зависимости через конструктор, связывание — в
  `dependencies.py`.
- **Инкапсуляция, наследование, полиморфизм, абстракция** — показаны на
  реальном коде на странице Architecture.

## Каталог паттернов

| Порождающие (5) | Структурные (7) | Поведенческие (11) |
|---|---|---|
| Singleton | Adapter | Observer |
| Factory Method | Bridge | Strategy |
| Abstract Factory | Composite | Command |
| Builder | Decorator | Memento |
| Prototype | Facade | State |
| | Flyweight | Iterator |
| | Proxy | Chain of Responsibility |
| | | Template Method |
| | | Mediator |
| | | Visitor |
| | | Interpreter |

К каждому паттерну есть 3 вопроса для теста и блок анализа. Данные хранятся в
`backend/app/seed/patterns.json`, учебные материалы — в `backend/app/content/`.

## Литература и нормативные источники

**Книги и статьи**

1. Gamma E., Helm R., Johnson R., Vlissides J. *Design Patterns: Elements of
   Reusable Object-Oriented Software.* — Addison-Wesley, 1994.
2. Freeman E., Robson E. *Head First Design Patterns.* 2nd ed. — O'Reilly, 2020.
3. Fowler M. *Patterns of Enterprise Application Architecture.* — Addison-Wesley, 2002.
4. Fowler M. *Refactoring: Improving the Design of Existing Code.* 2nd ed. — Addison-Wesley, 2018.
5. Martin R. C. *Agile Software Development: Principles, Patterns, and Practices.* — Prentice Hall, 2002.
6. Martin R. C. *Clean Architecture.* — Prentice Hall, 2017.
7. Evans E. *Domain-Driven Design: Tackling Complexity in the Heart of Software.* — Addison-Wesley, 2003.
8. Shvets A. *Dive Into Design Patterns.* — refactoring.guru, 2019.
9. Liskov B., Wing J. A behavioral notion of subtyping // *ACM Transactions on
   Programming Languages and Systems.* — 1994. — Vol. 16, No. 6. — P. 1811–1841.

**Стандарты и рекомендации**

10. ISO/IEC 25010:2023. Systems and software Quality Requirements and Evaluation
    (SQuaRE) — Product quality model.
11. NIST SP 800-63B. Digital Identity Guidelines: Authentication and Lifecycle Management.
12. OWASP Password Storage Cheat Sheet; OWASP Session Management Cheat Sheet.
13. RFC 8018. PKCS #5: Password-Based Cryptography Specification Version 2.1 (PBKDF2).

**Законодательство Республики Казахстан**

14. Закон РК от 21 мая 2013 года № 94-V «О персональных данных и их защите».
15. Закон РК от 24 ноября 2015 года № 418-V «Об информатизации».

## Сторонние компоненты

| Компонент | Лицензия |
|---|---|
| FastAPI, Starlette, Pydantic, uvicorn, httpx2 | MIT / BSD-3-Clause |
| SQLAlchemy | MIT |
| pytest | MIT |
| Шрифты Orbitron, Russo One, Exo 2, JetBrains Mono, Share Tech Mono (Google Fonts) | SIL Open Font License 1.1 |
| Swagger UI (подключается FastAPI с CDN) | Apache 2.0 |
