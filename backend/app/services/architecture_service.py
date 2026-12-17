"""Describes how design patterns are used inside PatternSense itself.

The code fragments are not copied by hand: they are read from the real
classes with ``inspect.getsource``, so the Architecture page always shows
the code that is actually running.
"""

from __future__ import annotations

import inspect
import textwrap
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from .. import (
    config,
    content_repository,
    dependencies,
    events,
    factories,
    models,
    repositories,
    security,
    strategies,
)
from ..config import PROJECT_DIR
from ..schemas import ArchitectureDecision, ArchitectureEntry, CodeSnippet, DesignPrinciple
from ..seed import loader
from . import account_service, pattern_service, quiz_service


@dataclass(frozen=True)
class _Snippet:
    title: str
    obj: Any


@dataclass(frozen=True)
class _Entry:
    key: str
    pattern: str
    category: str  # creational | structural | behavioral | architectural
    layer: str
    problem: str
    solution: str
    benefit: str
    snippets: tuple[_Snippet, ...]


ENTRIES: tuple[_Entry, ...] = (
    _Entry(
        key="singleton",
        category="creational",
        pattern="Singleton",
        layer="Конфигурация",
        problem="Настройки (URL базы, порог прохождения теста, CORS) нужны роутерам, сервисам и "
        "слушателям событий. Если каждый модуль создаст свой объект, значения могут разойтись.",
        solution="Метакласс SingletonMeta возвращает один и тот же объект Settings при каждом вызове. "
        "Создание защищено блокировкой (double-checked locking), так как uvicorn обслуживает "
        "запросы в нескольких потоках.",
        benefit="Переменные окружения читаются один раз, а всё приложение видит одинаковую конфигурацию.",
        snippets=(
            _Snippet("SingletonMeta — потокобезопасный Singleton", config.SingletonMeta),
            _Snippet("Получение настроек", config.get_settings),
        ),
    ),
    _Entry(
        key="factory",
        category="creational",
        pattern="Factory Method",
        layer="Загрузка данных",
        problem="Каждая категория паттернов — свой ORM-класс (CreationalPattern, StructuralPattern, "
        "BehavioralPattern). Загрузчику нужно создавать нужный класс по строке из JSON.",
        solution="Базовый PatternCreator содержит общий алгоритм (проверка полей, нормализация, "
        "вопросы теста), а подклассы переопределяют только фабричный метод make_pattern().",
        benefit="Новая категория = новый класс-создатель; код загрузчика не меняется (Open/Closed).",
        snippets=(
            _Snippet("Абстрактный создатель", factories.PatternCreator),
            _Snippet("Конкретный создатель", factories.CreationalCreator),
            _Snippet("Использование при заполнении базы", loader.seed),
        ),
    ),
    _Entry(
        key="strategy",
        category="behavioral",
        pattern="Strategy",
        layer="Сервисы: поиск и фильтрация",
        problem="Каталог ищется тремя способами (по имени, по всему тексту, с опечатками) и "
        "фильтруется по категории и статусу изучения. Цепочка if/elif по режимам быстро разрастается.",
        solution="Каждый алгоритм — отдельный класс с общим интерфейсом. PatternFinder (контекст) "
        "применяет переданные ему фильтры и стратегию поиска, не зная их устройства.",
        benefit="Режим поиска выбирается параметром mode=..., новая стратегия добавляется одним классом.",
        snippets=(
            _Snippet("Нечёткий поиск — одна из стратегий", strategies.FuzzySearch),
            _Snippet("Контекст PatternFinder", strategies.PatternFinder),
            _Snippet("Выбор стратегии в сервисе", pattern_service.PatternService.search),
        ),
    ),
    _Entry(
        key="repository",
        category="architectural",
        pattern="Repository",
        layer="Доступ к данным",
        problem="Если сервисы сами пишут SQLAlchemy-запросы, бизнес-логика смешивается с деталями "
        "хранения, а код сложно тестировать и менять.",
        solution="Репозитории предоставляют методы уровня предметной области: list_all(), "
        "get_by_slug(), get_or_create(). Общий CRUD вынесен в generic-класс SqlAlchemyRepository. Repository не входит в 23 паттерна GoF: "
        "это архитектурный паттерн из «Patterns of Enterprise Application Architecture» "
        "(M. Fowler, 2002) и «Domain-Driven Design» (E. Evans, 2003).",
        benefit="Сервисы зависят от простого интерфейса (DIP), а все запросы к БД собраны в одном модуле.",
        snippets=(
            _Snippet("Базовый generic-репозиторий", repositories.SqlAlchemyRepository),
            _Snippet("Репозиторий паттернов", repositories.PatternRepository),
            _Snippet("Репозиторий над JSON-файлами учебных материалов", content_repository.ContentRepository),
        ),
    ),
    _Entry(
        key="observer",
        category="behavioral",
        pattern="Observer",
        layer="События предметной области",
        problem="После теста нужно обновить прогресс, отметить освоенный паттерн и записать событие "
        "в журнал. Если всё это делает QuizService, он знает слишком много.",
        solution="QuizService только проверяет ответы и публикует QuizCompleted в EventBus. Слушатели "
        "ProgressListener и ActivityLogListener подписаны на события и реагируют независимо.",
        benefit="Новая реакция на событие (достижение, уведомление) — новый слушатель без изменения сервиса.",
        snippets=(
            _Snippet("EventBus — субъект", events.EventBus),
            _Snippet("Слушатель прогресса", events.ProgressListener),
            _Snippet("Публикация события в QuizService.submit", quiz_service.QuizService.submit),
            _Snippet("Подписка слушателей", events.build_event_bus),
        ),
    ),
    _Entry(
        key="facade",
        pattern="Facade",
        category="structural",
        layer="Аккаунты",
        problem="Регистрация и вход затрагивают репозитории пользователей и сессий, хеширование, "
        "ограничение попыток и гостевой прогресс. Если роутеры управляют этим сами, правила "
        "безопасности дублируются и легко нарушаются.",
        solution="AccountFacade предоставляет методы уровня сценария — register, login, logout, "
        "authenticate, delete_account — и скрывает порядок шагов. Роутер только переводит HTTP в "
        "вызов фасада и ставит HttpOnly-cookie.",
        benefit="Правила безопасности собраны в одном классе, роутеры тонкие, логика входа "
        "тестируется без HTTP (SRP).",
        snippets=(
            _Snippet("Фасад: вход с защитой от перебора", account_service.AccountFacade.login),
            _Snippet("Фасад: регистрация с сохранением гостевого прогресса", account_service.AccountFacade.register),
            _Snippet("Сборка фасада из подсистем", dependencies.get_account_facade),
        ),
    ),
    _Entry(
        key="adapter",
        pattern="Adapter",
        category="structural",
        layer="Безопасность",
        problem="hashlib.pbkdf2_hmac работает с байтами, не создаёт соль, не хранит параметры и не "
        "сравнивает хеши за постоянное время. Эти детали не должны попадать в логику аккаунтов.",
        solution="Интерфейс PasswordHasher описывает то, что нужно приложению: hash, verify, "
        "needs_rehash. Pbkdf2PasswordHasher адаптирует к нему функцию стандартной библиотеки "
        "(PBKDF2-HMAC-SHA512, 210 000 итераций, соль 16 байт, hmac.compare_digest).",
        benefit="AccountFacade зависит от абстракции (DIP); замена алгоритма, например на Argon2, — "
        "новый адаптер без изменения фасада (OCP).",
        snippets=(
            _Snippet("Target — интерфейс, нужный приложению", security.PasswordHasher),
            _Snippet("Adapter над hashlib", security.Pbkdf2PasswordHasher),
        ),
    ),
)


def _relative_file(obj: Any) -> str:
    path = Path(inspect.getsourcefile(obj) or "")
    try:
        return path.resolve().relative_to(PROJECT_DIR).as_posix()
    except ValueError:
        return path.name


def _source(obj: Any) -> str:
    if isinstance(obj, property):
        obj = obj.fget
    return textwrap.dedent(inspect.getsource(obj)).rstrip()


def _snippet(item: _Snippet) -> CodeSnippet:
    target = item.obj.fget if isinstance(item.obj, property) else item.obj
    return CodeSnippet(title=item.title, file=_relative_file(target), code=_source(target))


@dataclass(frozen=True)
class _Principle:
    key: str
    name: str
    group: str  # "OOP" | "SOLID"
    summary: str
    in_project: str
    snippets: tuple[_Snippet, ...]


PRINCIPLES: tuple[_Principle, ...] = (
    _Principle(
        key="encapsulation",
        name="Инкапсуляция",
        group="OOP",
        summary="Объект прячет состояние и детали реализации за небольшим набором методов.",
        in_project="LoginThrottle хранит счётчики попыток в приватном словаре под блокировкой; снаружи "
        "доступны только retry_after, register_failure и reset. Формат хеша пароля известен только адаптеру.",
        snippets=(_Snippet("Состояние скрыто внутри LoginThrottle", security.LoginThrottle),),
    ),
    _Principle(
        key="inheritance",
        name="Наследование и полиморфизм",
        group="OOP",
        summary="Подклассы переиспользуют общее поведение и переопределяют различающиеся части; "
        "код работает с базовым типом.",
        in_project="CreationalPattern, StructuralPattern и BehavioralPattern наследуют Pattern "
        "(single-table inheritance в SQLAlchemy) и задают свои подпись, цвет и назначение. "
        "API и фронтенд используют свойства color и category_label, не проверяя тип.",
        snippets=(
            _Snippet("Подкласс категории", models.StructuralPattern),
            _Snippet("Полиморфные свойства базового класса", models.Pattern.color),
        ),
    ),
    _Principle(
        key="abstraction",
        name="Абстракция",
        group="OOP",
        summary="Клиент видит только существенные операции, а не устройство.",
        in_project="SearchStrategy и PasswordHasher — абстрактные базовые классы (abc.ABC): сервисы "
        "знают, что можно сделать, но не знают как.",
        snippets=(_Snippet("Абстрактная стратегия поиска", strategies.SearchStrategy),),
    ),
    _Principle(
        key="srp",
        name="SRP — единственная ответственность",
        group="SOLID",
        summary="У класса одна причина для изменения.",
        in_project="QuizService только проверяет ответы. Обновление прогресса — ProgressListener, "
        "журнал — ActivityLogListener, SQL — репозитории, правила входа — AccountFacade.",
        snippets=(_Snippet("Слушатель делает одну вещь", events.ActivityLogListener),),
    ),
    _Principle(
        key="ocp",
        name="OCP — открытость/закрытость",
        group="SOLID",
        summary="Поведение расширяется добавлением кода, а не правкой существующего.",
        in_project="Новый режим поиска — класс и строка в SEARCH_STRATEGIES; новая категория — "
        "создатель в CREATORS; новая реакция на тест — подписчик в build_event_bus.",
        snippets=(_Snippet("Реестр создателей", factories.get_creator),),
    ),
    _Principle(
        key="lsp",
        name="LSP — подстановка Лисков",
        group="SOLID",
        summary="Наследник можно подставить вместо родителя без изменения корректности программы.",
        in_project="Любая SearchStrategy возвращает подмножество переданного списка, поэтому PatternFinder "
        "работает с любой из них. Pbkdf2PasswordHasher выполняет контракт PasswordHasher полностью — "
        "в проекте нет наследников, которые «отключают» методы родителя.",
        snippets=(_Snippet("Контекст, работающий с любой стратегией", strategies.PatternFinder),),
    ),
    _Principle(
        key="isp",
        name="ISP — разделение интерфейсов",
        group="SOLID",
        summary="Клиенты не должны зависеть от методов, которые им не нужны.",
        in_project="Интерфейсы узкие: PasswordHasher — три метода, SearchStrategy и FilterStrategy — "
        "по одному. Репозитории разделены по агрегатам, а не собраны в один «DataAccess».",
        snippets=(_Snippet("Узкий интерфейс фильтра", strategies.FilterStrategy),),
    ),
    _Principle(
        key="dip",
        name="DIP — инверсия зависимостей",
        group="SOLID",
        summary="Модули верхнего уровня зависят от абстракций; конкретные реализации подставляются снаружи.",
        in_project="Сервисы получают репозитории, шину событий и настройки через конструктор, а FastAPI "
        "Depends() собирает граф зависимостей. В тестах те же сервисы работают с базой в памяти.",
        snippets=(
            _Snippet("Фасад получает зависимости через конструктор", account_service.AccountFacade.__init__),
            _Snippet("Сборка сервиса в dependencies.py", dependencies.get_quiz_service),
        ),
    ),
)


DECISIONS: tuple[ArchitectureDecision, ...] = (
    ArchitectureDecision(
        title="Модульный монолит вместо микросервисов",
        decision="Один процесс FastAPI со слоями routers → services → repositories.",
        alternatives="Микросервисы, отдельный сервис авторизации.",
        reason="Учебный проект с одной командой и одной базой: микросервисы добавили бы сеть, "
        "развёртывание и согласованность данных без выгоды. Слои и паттерны дают нужную модульность.",
    ),
    ArchitectureDecision(
        title="SQLite + SQLAlchemy ORM",
        decision="Файл базы рядом с приложением; доступ только через репозитории.",
        alternatives="PostgreSQL, «сырой» SQL.",
        reason="Ноль настройки для запуска и проверки. Благодаря Repository переход на PostgreSQL "
        "сводится к смене PATTERNSENSE_DB_URL.",
    ),
    ArchitectureDecision(
        title="Сессия в HttpOnly-cookie, токен хранится как SHA-256",
        decision="Случайный токен 256 бит, cookie HttpOnly + SameSite=Strict (+ Secure за HTTPS); "
        "сервер может завершить сессию в любой момент.",
        alternatives="JWT в localStorage.",
        reason="localStorage доступен любому скрипту (риск XSS), а JWT сложно отозвать. "
        "Серверные сессии проще и надёжнее для одного сервера.",
    ),
    ArchitectureDecision(
        title="PBKDF2-HMAC-SHA512 из стандартной библиотеки",
        decision="210 000 итераций, соль 16 байт, параметры хранятся вместе с хешем, "
        "автоматическое перехеширование при усилении настроек.",
        alternatives="bcrypt, Argon2id (внешние пакеты).",
        reason="Соответствует OWASP Password Storage Cheat Sheet и NIST SP 800-63B без новых "
        "зависимостей. Adapter позволяет перейти на Argon2id заменой одного класса.",
    ),
    ArchitectureDecision(
        title="Минимизация персональных данных",
        decision="Хранятся только имя пользователя и хеш пароля; есть удаление аккаунта со всеми данными; "
        "ответы на вход не раскрывают, существует ли пользователь.",
        alternatives="Email, профиль, аналитика.",
        reason="Закон РК № 94-V «О персональных данных и их защите» требует собирать только "
        "необходимые данные и давать субъекту право на их удаление.",
    ),
    ArchitectureDecision(
        title="Учебные материалы — JSON-файлы под контролем версий",
        decision="Каталог (patterns.json) синхронизируется с базой при старте; сравнения, рефакторинги "
        "и кейсы читаются из файлов и проверяются Pydantic-схемами.",
        alternatives="Админ-панель и хранение в базе.",
        reason="Материалы одинаковы для всех и меняются через ревью кода; тесты запускают каждый "
        "пример кода, так что сломанный пример не попадёт в продукт.",
    ),
    ArchitectureDecision(
        title="Лёгкая миграция схемы вместо Alembic",
        decision="create_schema() создаёт новые таблицы и добавляет новые nullable-столбцы.",
        alternatives="Alembic.",
        reason="Схема меняется редко и только добавлением; полноценный инструмент миграций будет "
        "оправдан при переходе на PostgreSQL или при изменении существующих столбцов.",
    ),
    ArchitectureDecision(
        title="Синхронные события внутри процесса",
        decision="EventBus создаётся на каждый запрос; слушатели работают в той же транзакции.",
        alternatives="Брокер сообщений (RabbitMQ, Redis Streams).",
        reason="Прогресс и журнал должны сохраняться атомарно с результатом теста. Брокер нужен, "
        "когда реакции станут долгими или переедут в другие процессы.",
    ),
)


class ArchitectureService:
    def principles(self) -> list[DesignPrinciple]:
        return [
            DesignPrinciple(
                key=item.key,
                name=item.name,
                group=item.group,
                summary=item.summary,
                in_project=item.in_project,
                snippets=[_snippet(s) for s in item.snippets],
            )
            for item in PRINCIPLES
        ]

    def decisions(self) -> list[ArchitectureDecision]:
        return list(DECISIONS)

    def describe(self) -> list[ArchitectureEntry]:
        return [
            ArchitectureEntry(
                key=entry.key,
                pattern=entry.pattern,
                category=entry.category,
                layer=entry.layer,
                problem=entry.problem,
                solution=entry.solution,
                benefit=entry.benefit,
                snippets=[_snippet(s) for s in entry.snippets],
            )
            for entry in ENTRIES
        ]
