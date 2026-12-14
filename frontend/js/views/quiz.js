// ========================================
// QUIZ VIEW: setup -> questions -> graded result
// ========================================

import { api } from "../api.js";
import { errorBlock, escapeHtml, loadingBlock, percent, toast } from "../utils.js";

const root = () => document.getElementById("quizRoot");

const quiz = {
    config: null,   // { pattern, category, size }
    data: null,     // response of GET /quiz
    answers: [],    // selected option index per question (or null)
    current: 0,
    submitting: false
};

let patternList = null;

// ------------------------------------------------------------------- setup

async function renderSetup() {
    root().innerHTML = loadingBlock();
    try {
        patternList ??= await api.patterns();
    } catch (error) {
        root().innerHTML = errorBlock(error);
        return;
    }

    const groups = { creational: "ПОРОЖДАЮЩИЕ", structural: "СТРУКТУРНЫЕ", behavioral: "ПОВЕДЕНЧЕСКИЕ" };
    const options = Object.entries(groups).map(([key, label]) => `
        <optgroup label="${label}">
            ${patternList.filter(p => p.category === key)
                .map(p => `<option value="${escapeHtml(p.slug)}">${escapeHtml(p.icon)} ${escapeHtml(p.name)}</option>`)
                .join("")}
        </optgroup>
    `).join("");

    root().innerHTML = `
        <div class="quiz-setup">
            <form class="panel setup-card" data-form="pattern">
                <div class="panel-label">// РЕЖИМ 01</div>
                <h3>ТЕСТ ПО ПАТТЕРНУ</h3>
                <p>3 вопроса по одному паттерну. Результат от 70% отмечает паттерн как <b>освоенный</b>.</p>
                <label class="field">
                    <span>Паттерн</span>
                    <select name="pattern" required>${options}</select>
                </label>
                <button class="btn btn-primary" type="submit">НАЧАТЬ →</button>
            </form>

            <form class="panel setup-card" data-form="mixed">
                <div class="panel-label">// РЕЖИМ 02</div>
                <h3>СМЕШАННЫЙ ТЕСТ</h3>
                <p>Случайные вопросы по всему каталогу или по одной категории. Подходит для повторения.</p>
                <label class="field">
                    <span>Категория</span>
                    <select name="category">
                        <option value="">ВСЕ КАТЕГОРИИ</option>
                        ${Object.entries(groups).map(([key, label]) => `<option value="${key}">${label}</option>`).join("")}
                    </select>
                </label>
                <label class="field">
                    <span>Количество вопросов</span>
                    <select name="size">
                        <option value="5">5</option>
                        <option value="10" selected>10</option>
                        <option value="15">15</option>
                    </select>
                </label>
                <button class="btn btn-secondary" type="submit">НАЧАТЬ →</button>
            </form>
        </div>
    `;

    root().querySelectorAll("form").forEach(form => {
        form.addEventListener("submit", event => {
            event.preventDefault();
            const data = new FormData(form);
            if (form.dataset.form === "pattern") {
                location.hash = `#/quiz/${encodeURIComponent(data.get("pattern"))}`;
            } else {
                startQuiz({ category: data.get("category"), size: Number(data.get("size")) });
            }
        });
    });
}

// --------------------------------------------------------------- questions

async function startQuiz(config) {
    quiz.config = config;
    root().innerHTML = loadingBlock("ГЕНЕРАЦИЯ ТЕСТА");
    try {
        quiz.data = await api.quiz(config);
    } catch (error) {
        root().innerHTML = errorBlock(error, "К ВЫБОРУ ТЕСТА");
        root().querySelector('[data-action="retry"]').addEventListener("click", () => {
            location.hash = "#/quiz";
            renderSetup();
        });
        return;
    }
    quiz.answers = quiz.data.questions.map(() => null);
    quiz.current = 0;
    renderQuestion();
}

function quizTitle() {
    if (quiz.data.pattern_slug) return quiz.data.questions[0]?.pattern_name ?? "";
    return "СМЕШАННЫЙ ТЕСТ";
}

function renderQuestion() {
    const { questions } = quiz.data;
    const question = questions[quiz.current];
    const answered = quiz.answers.filter(a => a !== null).length;
    const isLast = quiz.current === questions.length - 1;
    const letters = ["A", "B", "C", "D", "E", "F"];

    root().innerHTML = `
        <div class="panel quiz-panel">
            <div class="quiz-head">
                <span class="panel-label">// ${escapeHtml(quizTitle())}</span>
                <span class="quiz-counter">ВОПРОС ${quiz.current + 1} / ${questions.length}</span>
            </div>

            <div class="quiz-steps" role="tablist" aria-label="Вопросы">
                ${questions.map((_, i) => `
                    <button type="button" role="tab" data-step="${i}"
                        class="quiz-step ${i === quiz.current ? "current" : ""} ${quiz.answers[i] !== null ? "done" : ""}"
                        aria-selected="${i === quiz.current}" aria-label="Вопрос ${i + 1}"></button>
                `).join("")}
            </div>

            ${quiz.data.pattern_slug ? "" : `<div class="quiz-tag">${escapeHtml(question.pattern_name)}</div>`}
            <h3 class="quiz-question" id="questionText">${escapeHtml(question.text)}</h3>

            <div class="quiz-options" role="radiogroup" aria-labelledby="questionText">
                ${question.options.map((option, i) => `
                    <button type="button" class="quiz-option ${quiz.answers[quiz.current] === i ? "selected" : ""}"
                        role="radio" aria-checked="${quiz.answers[quiz.current] === i}" data-option="${i}">
                        <span class="option-letter">${letters[i]}</span>
                        <span>${escapeHtml(option)}</span>
                    </button>
                `).join("")}
            </div>

            <div class="quiz-nav">
                <button type="button" class="btn btn-ghost" data-nav="prev" ${quiz.current === 0 ? "disabled" : ""}>← НАЗАД</button>
                <span class="quiz-hint">Клавиши 1–${question.options.length} · ← →</span>
                ${isLast
                    ? `<button type="button" class="btn btn-primary" data-nav="finish" ${answered < questions.length ? "disabled" : ""}>ЗАВЕРШИТЬ ✓</button>`
                    : `<button type="button" class="btn btn-primary" data-nav="next">ДАЛЕЕ →</button>`}
            </div>
            ${isLast && answered < questions.length
                ? `<p class="quiz-warning">Ответь на все вопросы, чтобы завершить тест (осталось ${questions.length - answered}).</p>`
                : ""}
        </div>
    `;

    const panel = root().querySelector(".quiz-panel");
    panel.addEventListener("click", event => {
        const option = event.target.closest("[data-option]");
        const step = event.target.closest("[data-step]");
        const nav = event.target.closest("[data-nav]")?.dataset.nav;

        if (option) selectOption(Number(option.dataset.option));
        if (step) goTo(Number(step.dataset.step));
        if (nav === "prev") goTo(quiz.current - 1);
        if (nav === "next") goTo(quiz.current + 1);
        if (nav === "finish") submit();
    });
}

function selectOption(index) {
    quiz.answers[quiz.current] = index;
    const isLast = quiz.current === quiz.data.questions.length - 1;
    renderQuestion();
    // Move on automatically to keep the flow fast.
    if (!isLast) setTimeout(() => goTo(quiz.current + 1), 260);
    else root().querySelector('[data-nav="finish"]')?.focus();
}

function goTo(index) {
    if (index < 0 || index >= quiz.data.questions.length) return;
    quiz.current = index;
    renderQuestion();
}

function onKeydown(event) {
    if (!quiz.data || quiz.submitting || !root().querySelector(".quiz-panel")) return;
    if (document.querySelector('[data-view="quiz"]').hidden) return;
    if (["INPUT", "SELECT", "TEXTAREA"].includes(document.activeElement?.tagName)) return;

    const number = Number(event.key);
    if (number >= 1 && number <= quiz.data.questions[quiz.current].options.length) {
        selectOption(number - 1);
    } else if (event.key === "ArrowRight") {
        goTo(quiz.current + 1);
    } else if (event.key === "ArrowLeft") {
        goTo(quiz.current - 1);
    }
}

// ------------------------------------------------------------------ result

async function submit() {
    if (quiz.submitting) return;
    quiz.submitting = true;
    root().innerHTML = loadingBlock("ПРОВЕРКА ОТВЕТОВ");

    const answers = quiz.data.questions.map((q, i) => ({ question_id: q.id, selected: quiz.answers[i] }));
    try {
        const result = await api.submitQuiz(quiz.data.pattern_slug, answers);
        renderResult(result);
    } catch (error) {
        toast(error.message, "error");
        renderQuestion();
    } finally {
        quiz.submitting = false;
    }
}

function scoreRing(score, passed) {
    const radius = 54;
    const length = 2 * Math.PI * radius;
    return `
        <svg class="score-ring ${passed ? "passed" : "failed"}" viewBox="0 0 128 128" role="img"
             aria-label="Результат ${percent(score)}">
            <circle class="ring-track" cx="64" cy="64" r="${radius}"></circle>
            <circle class="ring-value" cx="64" cy="64" r="${radius}"
                stroke-dasharray="${length}" stroke-dashoffset="${length}"
                style="--target:${length * (1 - score)}"></circle>
            <text x="64" y="70" text-anchor="middle">${percent(score)}</text>
        </svg>
    `;
}

function renderResult(result) {
    const threshold = quiz.data.pass_threshold;
    const review = result.answers.map((answer, i) => `
        <li class="review-item ${answer.is_correct ? "ok" : "bad"}">
            <div class="review-head">
                <span class="review-icon" aria-hidden="true">${answer.is_correct ? "✓" : "✕"}</span>
                <span class="review-status">${answer.is_correct ? "ВЕРНО" : "ОШИБКА"}</span>
                <span class="review-number">#${i + 1}</span>
            </div>
            <p class="review-question">${escapeHtml(answer.text)}</p>
            ${answer.is_correct ? "" : `<p class="review-yours">Твой ответ: ${escapeHtml(answer.options[answer.selected])}</p>`}
            <p class="review-correct">Правильно: ${escapeHtml(answer.options[answer.correct_index])}</p>
            ${answer.explanation ? `<p class="review-explanation">${escapeHtml(answer.explanation)}</p>` : ""}
        </li>
    `).join("");

    const verdict = result.passed
        ? `<span class="badge badge--good">✓ ТЕСТ ПРОЙДЕН</span>`
        : `<span class="badge badge--bad">✕ НУЖНО ≥ ${percent(threshold)}</span>`;
    const masteredNote = result.passed && result.pattern_slug
        ? `<p class="result-note">Паттерн отмечен как <b>освоенный</b> — смотри Dashboard.</p>`
        : "";

    root().innerHTML = `
        <div class="panel result-panel">
            <div class="result-summary">
                ${scoreRing(result.score, result.passed)}
                <div>
                    <div class="panel-label">// ${escapeHtml(quizTitle())}</div>
                    <h3 class="result-title">${result.correct} из ${result.total} правильно</h3>
                    ${verdict}
                    ${masteredNote}
                    <div class="result-actions">
                        <button class="btn btn-primary" type="button" data-result="retry">↻ ЕЩЁ РАЗ</button>
                        <a class="btn btn-ghost" href="#/quiz" data-result="setup">ДРУГОЙ ТЕСТ</a>
                        <a class="btn btn-secondary" href="#/dashboard">DASHBOARD</a>
                    </div>
                </div>
            </div>
            <h4 class="review-title">// РАЗБОР ОТВЕТОВ</h4>
            <ol class="review-list">${review}</ol>
        </div>
    `;

    // Start the ring animation on the next frame.
    requestAnimationFrame(() => root().querySelector(".score-ring")?.classList.add("animate"));

    root().querySelector('[data-result="retry"]').addEventListener("click", () => startQuiz(quiz.config));
    root().querySelector('[data-result="setup"]').addEventListener("click", event => {
        // The hash may already be "#/quiz": render the setup screen explicitly.
        if (location.hash === "#/quiz") {
            event.preventDefault();
            renderSetup();
        }
    });
}

// -------------------------------------------------------------------- init

let keyboardBound = false;

export function initQuiz(slug) {
    if (!keyboardBound) {
        document.addEventListener("keydown", onKeydown);
        keyboardBound = true;
    }
    if (slug) startQuiz({ pattern: slug });
    else renderSetup();
}
