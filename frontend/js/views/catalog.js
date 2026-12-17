// ========================================
// CATALOG VIEW: cards, search, filters, progress
// ========================================

import { api } from "../api.js";
import { debounce, errorBlock, escapeHtml, highlightPython, loadingBlock, percent, plural, toast } from "../utils.js";

const state = {
    query: "",
    mode: "fulltext",
    category: "",
    status: "",
    patterns: [],
    total: 0,
    progress: new Map(), // slug -> { best_score, mastered }
    details: new Map(),  // slug -> full pattern (lazy loaded)
    initialized: false,
    requestId: 0
};

const grid = () => document.getElementById("cardsGrid");

// ---------------------------------------------------------------- progress

async function loadProgress() {
    const data = await api.progress();
    state.progress = new Map(data.items.map(item => [item.pattern_slug, item]));
    state.total = data.total_patterns;
    renderProgress(data);
}

function renderProgress({ studied, mastered, total_patterns: total }) {
    document.getElementById("learnedCount").textContent = studied;
    document.getElementById("masteredCount").textContent = mastered;
    document.getElementById("totalCount").textContent = total;
    document.getElementById("heroCount").textContent = total;
    document.getElementById("heroStats").textContent =
        `[ ${total} PATTERNS ] — [ 03 CATEGORIES ] — [ ${percent(total ? mastered / total : 0)} MASTERED ]`;

    const studiedPct = total ? (studied / total) * 100 : 0;
    document.getElementById("progressFill").style.width = `${studiedPct}%`;
    document.getElementById("masteredFill").style.width = `${total ? (mastered / total) * 100 : 0}%`;
    document.getElementById("progressBar").setAttribute("aria-valuenow", Math.round(studiedPct));
}

// ------------------------------------------------------------------- cards

function statusMark(slug) {
    const record = state.progress.get(slug);
    if (!record) return "";
    if (record.mastered) return `★ MASTERED · ${percent(record.best_score)}`;
    return record.best_score > 0 ? `✓ STUDIED · ТЕСТ ${percent(record.best_score)}` : "✓ STUDIED";
}

function createCard(pattern, order) {
    const container = document.createElement("article");
    container.className = "card-container";
    container.dataset.slug = pattern.slug;
    container.style.setProperty("--card-color", pattern.color);
    container.style.setProperty("--card-glow", `${pattern.color}55`);
    container.dataset.delay = String((order % 3) * 90);

    container.innerHTML = `
        <div class="card" tabindex="0" role="button" aria-pressed="false"
             aria-label="${escapeHtml(pattern.name)}: открыть описание">
            <div class="card-front">
                <div class="card-top">
                    <span class="card-number">PATTERN #${String(pattern.position).padStart(2, "0")}</span>
                    <span class="learned-mark">${statusMark(pattern.slug)}</span>
                </div>
                <div>
                    <div class="card-icon" aria-hidden="true">${escapeHtml(pattern.icon)}</div>
                    <h3 class="card-name">${escapeHtml(pattern.name)}</h3>
                    <div class="card-category">${escapeHtml(pattern.category_label)}</div>
                    <p class="card-slogan">${escapeHtml(pattern.slogan)}</p>
                </div>
                <div class="card-hint">[ CLICK TO ACCESS DATA ]</div>
            </div>
            <div class="card-back" aria-hidden="true">
                <div class="back-header">
                    <h3>${escapeHtml(pattern.name)}</h3>
                    <span class="close-hint">↻ BACK</span>
                </div>
                <div class="back-content">${loadingBlock("ДЕШИФРОВКА")}</div>
                <div class="back-actions">
                    <a class="mini-btn" href="#/quiz/${encodeURIComponent(pattern.slug)}">⚡ ПРОЙТИ ТЕСТ</a>
                </div>
            </div>
        </div>
    `;

    const card = container.querySelector(".card");
    card.addEventListener("click", event => {
        // Links and buttons inside the card work without flipping it.
        if (event.target.closest("a, button")) return;
        flipCard(container, pattern);
    });
    card.addEventListener("keydown", event => {
        if (event.target !== card) return;
        if (event.key === "Enter" || event.key === " ") {
            event.preventDefault();
            flipCard(container, pattern);
        }
    });
    return container;
}

async function flipCard(container, pattern) {
    const flipped = container.classList.toggle("flipped");
    const card = container.querySelector(".card");
    card.setAttribute("aria-pressed", String(flipped));
    container.querySelector(".card-back").setAttribute("aria-hidden", String(!flipped));
    container.querySelector(".card-front").setAttribute("aria-hidden", String(flipped));

    if (!flipped) return;
    await Promise.all([loadDetails(container, pattern), markStudied(container, pattern)]);
}

async function loadDetails(container, pattern) {
    const content = container.querySelector(".back-content");
    try {
        if (!state.details.has(pattern.slug)) {
            state.details.set(pattern.slug, await api.pattern(pattern.slug));
        }
        content.innerHTML = renderDetails(state.details.get(pattern.slug));
    } catch (error) {
        content.innerHTML = `<p class="inline-error">${escapeHtml(error.message)}</p>`;
    }
}

function renderDetails(detail) {
    const uses = detail.uses.map(use => `<li>${escapeHtml(use)}</li>`).join("");
    return `
        <h4>// ОПИСАНИЕ</h4>
        <p>${escapeHtml(detail.description)}</p>
        <h4>// КОГДА ИСПОЛЬЗОВАТЬ</h4>
        <ul>${uses}</ul>
        <h4>// PYTHON IMPLEMENTATION</h4>
        <pre><code>${highlightPython(detail.code)}</code></pre>
        <h4>// REAL WORLD EXAMPLE</h4>
        <p class="real-example">${escapeHtml(detail.life)}</p>
        ${renderAnalysis(detail.analysis)}
    `;
}

function renderAnalysis(analysis) {
    if (!analysis) return "";
    const list = items => `<ul>${items.map(item => `<li>${escapeHtml(item)}</li>`).join("")}</ul>`;
    const block = (title, items) => (items && items.length ? `<h4>${title}</h4>${list(items)}` : "");
    const related = (analysis.related || [])
        .map(slug => `<a class="related-link" href="#/pattern/${encodeURIComponent(slug)}">${escapeHtml(slug)}</a>`)
        .join(" ");
    return `
        ${block("// ПРЕИМУЩЕСТВА", analysis.pros)}
        ${block("// НЕДОСТАТКИ", analysis.cons)}
        ${analysis.alternatives ? `<h4>// АЛЬТЕРНАТИВЫ</h4><p>${escapeHtml(analysis.alternatives)}</p>` : ""}
        ${related ? `<h4>// СВЯЗАННЫЕ ПАТТЕРНЫ</h4><p class="related-list">${related}</p>` : ""}
    `;
}

async function markStudied(container, pattern) {
    if (state.progress.has(pattern.slug)) return;
    try {
        const data = await api.markStudied(pattern.slug);
        state.progress = new Map(data.items.map(item => [item.pattern_slug, item]));
        renderProgress(data);
        container.querySelector(".learned-mark").textContent = statusMark(pattern.slug);
    } catch (error) {
        toast(`Прогресс не сохранён: ${error.message}`, "error");
    }
}

// ------------------------------------------------------------------ render

function renderCards() {
    const root = grid();
    root.innerHTML = "";

    const count = document.getElementById("resultCount");
    count.textContent = `${state.patterns.length} ${plural(state.patterns.length, "паттерн", "паттерна", "паттернов")}`;

    if (state.patterns.length === 0) {
        root.innerHTML = `
            <div class="no-results">
                [ ERROR 404 ]<br><br>ПАТТЕРН НЕ НАЙДЕН
                ${state.mode !== "fuzzy" && state.query ? `<br><br><button class="mini-btn" type="button" data-action="try-fuzzy">ИСКАТЬ С ОПЕЧАТКАМИ</button>` : ""}
            </div>
        `;
        return;
    }

    state.patterns.forEach((pattern, index) => root.appendChild(createCard(pattern, index)));
    observeCards();
}

let cardObserver;

function observeCards() {
    cardObserver?.disconnect();
    cardObserver = new IntersectionObserver(entries => {
        entries.forEach(entry => {
            if (entry.isIntersecting) {
                // Small stagger so a row of cards appears one after another.
                const target = entry.target;
                setTimeout(() => target.classList.add("visible"), Number(target.dataset.delay || 0));
                cardObserver.unobserve(entry.target);
            }
        });
    }, { threshold: 0.08 });
    grid().querySelectorAll(".card-container").forEach(card => cardObserver.observe(card));
}

async function loadPatterns() {
    // Ignore responses of outdated requests when the user types quickly.
    const requestId = ++state.requestId;
    try {
        const patterns = await api.patterns({
            q: state.query,
            mode: state.mode,
            category: state.category,
            status: state.status
        });
        if (requestId !== state.requestId) return;
        state.patterns = patterns;
        renderCards();
    } catch (error) {
        if (requestId !== state.requestId) return;
        grid().innerHTML = errorBlock(error);
    }
}

// ----------------------------------------------------------------- actions

export function randomPattern() {
    const cards = [...grid().querySelectorAll(".card-container")];
    if (cards.length === 0) return;

    const selected = cards[Math.floor(Math.random() * cards.length)];
    selected.classList.add("visible");
    selected.scrollIntoView({ behavior: "smooth", block: "center" });
    selected.classList.add("highlight");
    setTimeout(() => selected.classList.remove("highlight"), 1600);

    setTimeout(() => {
        if (!selected.classList.contains("flipped")) {
            const pattern = state.patterns.find(p => p.slug === selected.dataset.slug);
            flipCard(selected, pattern);
        }
    }, 650);
}

function setActive(selector, button) {
    document.querySelectorAll(selector).forEach(btn => {
        const active = btn === button;
        btn.classList.toggle("active", active);
        btn.setAttribute("aria-pressed", String(active));
    });
}

function bindControls() {
    const input = document.getElementById("searchInput");
    const reload = debounce(loadPatterns, 220);

    input.addEventListener("input", () => {
        state.query = input.value.trim();
        reload();
    });

    document.getElementById("searchMode").addEventListener("change", event => {
        state.mode = event.target.value;
        if (state.query) loadPatterns();
    });

    document.querySelectorAll(".filter-btn").forEach(button => {
        button.addEventListener("click", () => {
            setActive(".filter-btn", button);
            state.category = button.dataset.filter;
            loadPatterns();
        });
    });

    document.querySelectorAll(".status-btn").forEach(button => {
        button.addEventListener("click", () => {
            setActive(".status-btn", button);
            state.status = button.dataset.status;
            loadPatterns();
        });
    });

    grid().addEventListener("click", event => {
        const action = event.target.closest("[data-action]")?.dataset.action;
        if (action === "retry") initCatalog(true);
        if (action === "try-fuzzy") {
            state.mode = "fuzzy";
            document.getElementById("searchMode").value = "fuzzy";
            loadPatterns();
        }
    });

    // "/" focuses the search field, like on many developer sites.
    document.addEventListener("keydown", event => {
        const typing = ["INPUT", "TEXTAREA", "SELECT"].includes(document.activeElement?.tagName);
        if (event.key === "/" && !typing && !document.querySelector('[data-view="catalog"]').hidden) {
            event.preventDefault();
            input.focus();
        }
    });
}

export async function initCatalog(force = false) {
    if (!state.initialized) {
        bindControls();
        state.initialized = true;
    } else if (!force) {
        // Coming back from another page: refresh marks after quizzes.
        try {
            await loadProgress();
            if (state.status) await loadPatterns();
            else grid().querySelectorAll(".card-container").forEach(card => {
                card.querySelector(".learned-mark").textContent = statusMark(card.dataset.slug);
            });
        } catch { /* the status indicator already shows the problem */ }
        return;
    }

    grid().innerHTML = loadingBlock();
    try {
        await loadProgress();
        await loadPatterns();
    } catch (error) {
        grid().innerHTML = errorBlock(error);
    }
}

// Opens a specific card, e.g. from the dashboard recommendation.
export async function openPattern(slug) {
    let card = grid().querySelector(`[data-slug="${CSS.escape(slug)}"]`);
    if (!card) {
        // The card may be hidden by filters: reset them and reload.
        state.query = "";
        state.category = "";
        state.status = "";
        document.getElementById("searchInput").value = "";
        setActive(".filter-btn", document.querySelector('.filter-btn[data-filter=""]'));
        setActive(".status-btn", document.querySelector('.status-btn[data-status=""]'));
        await loadPatterns();
        card = grid().querySelector(`[data-slug="${CSS.escape(slug)}"]`);
    }
    if (!card) return;

    card.classList.add("visible", "highlight");
    card.scrollIntoView({ behavior: "smooth", block: "center" });
    setTimeout(() => card.classList.remove("highlight"), 1600);
    if (!card.classList.contains("flipped")) {
        flipCard(card, state.patterns.find(p => p.slug === slug));
    }
}
