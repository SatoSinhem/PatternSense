"""Pydantic schemas: validation of input data and shape of API responses."""

from __future__ import annotations

from datetime import datetime
from enum import Enum
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator


class Category(str, Enum):
    creational = "creational"
    structural = "structural"
    behavioral = "behavioral"


class SearchMode(str, Enum):
    name = "name"
    fulltext = "fulltext"
    fuzzy = "fuzzy"


class StatusFilterValue(str, Enum):
    new = "new"
    studied = "studied"
    mastered = "mastered"


class ORMModel(BaseModel):
    model_config = ConfigDict(from_attributes=True)


# ------------------------------------------------------------------ patterns


class PatternSummary(ORMModel):
    slug: str
    name: str
    category: Category
    category_label: str
    color: str
    icon: str
    slogan: str
    position: int


class PatternAnalysis(BaseModel):
    pros: list[str] = []
    cons: list[str] = []
    alternatives: str = ""
    related: list[str] = []


class PatternDetail(PatternSummary):
    description: str
    uses: list[str]
    code: str
    life: str
    category_purpose: str
    analysis: PatternAnalysis = PatternAnalysis()
    question_count: int = 0

    @field_validator("analysis", mode="before")
    @classmethod
    def empty_analysis(cls, value):
        return value or {}


class CategoryInfo(BaseModel):
    key: Category
    label: str
    color: str
    purpose: str
    total: int


# ---------------------------------------------------------------------- quiz


class QuestionOut(BaseModel):
    """A question as the learner sees it: without the correct answer."""

    id: int
    text: str
    options: list[str]
    pattern_slug: str
    pattern_name: str


class QuizOut(BaseModel):
    pattern_slug: str | None
    questions: list[QuestionOut]
    pass_threshold: float


class AnswerIn(BaseModel):
    question_id: int = Field(ge=1)
    selected: int = Field(ge=0, le=9)


class QuizSubmitIn(BaseModel):
    pattern_slug: str | None = Field(
        default=None, max_length=60, description="Slug of the pattern, or null for a mixed quiz"
    )
    answers: list[AnswerIn] = Field(min_length=1, max_length=20)

    @field_validator("answers")
    @classmethod
    def unique_questions(cls, answers: list[AnswerIn]) -> list[AnswerIn]:
        ids = [answer.question_id for answer in answers]
        if len(ids) != len(set(ids)):
            raise ValueError("each question can be answered only once")
        return answers


class AnswerResult(BaseModel):
    question_id: int
    text: str
    options: list[str]
    selected: int
    correct_index: int
    is_correct: bool
    explanation: str
    pattern_slug: str


class QuizResultOut(BaseModel):
    id: int
    pattern_slug: str | None
    correct: int
    total: int
    score: float
    passed: bool
    answers: list[AnswerResult]


# ------------------------------------------------------------------ progress


class ProgressItem(BaseModel):
    pattern_slug: str
    pattern_name: str
    studied_at: datetime
    best_score: float
    mastered: bool


class ProgressOut(BaseModel):
    total_patterns: int
    studied: int
    mastered: int
    items: list[ProgressItem]


# ----------------------------------------------------------------- dashboard


class CategoryStats(BaseModel):
    key: Category
    label: str
    color: str
    total: int
    studied: int
    mastered: int


class QuizHistoryItem(BaseModel):
    id: int
    pattern_slug: str | None
    pattern_name: str
    correct: int
    total: int
    score: float
    passed: bool
    created_at: datetime


class ActivityOut(ORMModel):
    kind: str
    message: str
    created_at: datetime


class Recommendation(BaseModel):
    slug: str
    name: str
    action: Literal["study", "quiz"]
    reason: str


class DashboardOut(BaseModel):
    total_patterns: int
    studied: int
    mastered: int
    completion: float
    pass_threshold: float
    quiz_attempts: int
    quizzes_passed: int
    average_score: float
    best_score: float
    categories: list[CategoryStats]
    history: list[QuizHistoryItem]
    activity: list[ActivityOut]
    recommendation: Recommendation | None


# -------------------------------------------------------------- architecture


class CodeSnippet(BaseModel):
    title: str
    file: str
    code: str


class ArchitectureEntry(BaseModel):
    key: str
    pattern: str
    category: Literal["creational", "structural", "behavioral", "architectural"]
    layer: str
    problem: str
    solution: str
    benefit: str
    snippets: list[CodeSnippet]


class DesignPrinciple(BaseModel):
    key: str
    name: str
    group: Literal["OOP", "SOLID"]
    summary: str
    in_project: str
    snippets: list[CodeSnippet]


class ArchitectureDecision(BaseModel):
    title: str
    decision: str
    alternatives: str
    reason: str


class ErrorOut(BaseModel):
    detail: str


# ------------------------------------------------------------------ accounts


class CredentialsIn(BaseModel):
    """Login form. Detailed rules are checked by ``AccountFacade``."""

    username: str = Field(min_length=1, max_length=50)
    password: str = Field(min_length=1, max_length=128)

    @field_validator("username")
    @classmethod
    def strip_username(cls, value: str) -> str:
        return value.strip()


class PasswordConfirmIn(BaseModel):
    password: str = Field(min_length=1, max_length=128)


class UserOut(ORMModel):
    """Public view of an account: no password hash, no internal ids."""

    username: str
    created_at: datetime


# ------------------------------------------------------------ learning content

Principle = Literal["SRP", "OCP", "LSP", "ISP", "DIP", "DRY"]
SlugStr = Annotated[str, Field(pattern=r"^[a-z0-9-]+$", max_length=60)]


class ComparisonCriterion(BaseModel):
    name: str
    values: list[str]


class Scenario(BaseModel):
    situation: str
    choice: str
    why: str


class Comparison(BaseModel):
    slug: SlugStr
    title: str
    patterns: list[str] = Field(min_length=2)
    question: str
    criteria: list[ComparisonCriterion] = Field(min_length=1)
    scenarios: list[Scenario] = Field(min_length=1)
    verdict: str

    @model_validator(mode="after")
    def check_table(self) -> Comparison:
        for criterion in self.criteria:
            if len(criterion.values) != len(self.patterns):
                raise ValueError(f"{self.slug}: criterion {criterion.name!r} needs one value per pattern")
        for scenario in self.scenarios:
            if scenario.choice not in self.patterns:
                raise ValueError(f"{self.slug}: scenario choice {scenario.choice!r} is not compared")
        return self


class Refactoring(BaseModel):
    slug: SlugStr
    title: str
    pattern: str | None = None
    principles: list[Principle] = Field(min_length=1)
    source: str | None = None
    smell: str
    problems: list[str] = Field(min_length=1)
    before: str
    after: str
    explanation: str
    result: str


class UmlClass(BaseModel):
    id: str
    name: str
    kind: Literal["class", "abstract", "interface", "event", "module", "library"] = "class"
    attrs: list[str] = []
    methods: list[str] = []
    col: int = Field(ge=0, le=3)
    row: int = Field(ge=0, le=4)


class UmlRelation(BaseModel):
    model_config = ConfigDict(populate_by_name=True, serialize_by_alias=True)

    source: str = Field(alias="from")
    target: str = Field(alias="to")
    kind: Literal["inherits", "implements", "association", "dependency", "aggregation", "composition"]
    label: str = ""


class UmlDiagram(BaseModel):
    classes: list[UmlClass] = Field(min_length=1)
    relations: list[UmlRelation] = []

    @model_validator(mode="after")
    def check_references(self) -> UmlDiagram:
        ids = [item.id for item in self.classes]
        if len(ids) != len(set(ids)):
            raise ValueError("UML class ids must be unique")
        cells = [(item.col, item.row) for item in self.classes]
        if len(cells) != len(set(cells)):
            raise ValueError("two UML classes share one grid cell")
        for relation in self.relations:
            if relation.source not in ids or relation.target not in ids:
                raise ValueError(f"UML relation {relation.source}->{relation.target} uses an unknown class")
        return self


class Case(BaseModel):
    slug: SlugStr
    title: str
    domain: str
    source: str | None = None
    patterns: list[str] = Field(min_length=1)
    principles: list[Principle] = []
    context: str
    problem: str
    solution: str
    code: str
    uml: UmlDiagram
    takeaways: list[str] = []
