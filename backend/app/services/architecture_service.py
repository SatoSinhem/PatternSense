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

from .. import config, events, factories, repositories, strategies
from ..config import PROJECT_DIR
from ..schemas import ArchitectureEntry, CodeSnippet
from ..seed import loader
from . import pattern_service, quiz_service


@dataclass(frozen=True)
class _Snippet:
    title: str
    obj: Any


@dataclass(frozen=True)
class _Entry:
    key: str
    pattern: str
    layer: str
    problem: str
    solution: str
    benefit: str
    snippets: tuple[_Snippet, ...]


ENTRIES: tuple[_Entry, ...] = (
    _Entry(
        key="singleton",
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
        ),
    ),
    _Entry(
        key="observer",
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
)


def _relative_file(obj: Any) -> str:
    path = Path(inspect.getsourcefile(obj) or "")
    try:
        return path.resolve().relative_to(PROJECT_DIR).as_posix()
    except ValueError:
        return path.name


def _source(obj: Any) -> str:
    return textwrap.dedent(inspect.getsource(obj)).rstrip()


class ArchitectureService:
    def describe(self) -> list[ArchitectureEntry]:
        return [
            ArchitectureEntry(
                key=entry.key,
                pattern=entry.pattern,
                layer=entry.layer,
                problem=entry.problem,
                solution=entry.solution,
                benefit=entry.benefit,
                snippets=[
                    CodeSnippet(title=s.title, file=_relative_file(s.obj), code=_source(s.obj))
                    for s in entry.snippets
                ],
            )
            for entry in ENTRIES
        ]
