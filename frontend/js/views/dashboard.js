// ========================================
// DASHBOARD VIEW: progress and quiz statistics
// ========================================

import { api } from "../api.js";
import { errorBlock, escapeHtml, formatDate, loadingBlock, percent, toast } from "../utils.js";

const root = () => document.getElementById("dashboardRoot");

function statTile(label, value, sub) {
    return `
        <div class="stat-tile">
            <div class="stat-label">${label}</div>
            <div class="stat-value">${value}</div>
            <div class="stat-sub">${sub}</div>
        </div>
    `;
}

function categoryRow(category) {
    const studiedPct = category.total ? (category.studied / category.total) * 100 : 0;
    const masteredPct = category.total ? (category.mastered / category.total) * 100 : 0;
    return `
        <div class="category-row" style="--cat:${escapeHtml(category.color)}">
            <div class="category-row-head">
                <span class="category-name"><i class="swatch"></i>${escapeHtml(category.label)}</span>
                <span class="category-values">изучено ${category.studied}/${category.total} · освоено ${category.mastered}/${category.total}</span>
            </div>
            <div class="stack-bar" role="img"
                 aria-label="${escapeHtml(category.label)}: изучено ${category.studied} из ${category.total}, освоено ${category.mastered}">
                <div class="stack-studied" style="width:${studiedPct}%"></div>
                <div class="stack-mastered" style="width:${masteredPct}%"></div>
            </div>
        </div>
    `;
}

// Bar chart of the latest quiz scores (oldest on the left) with the pass line.
function historyChart(history, threshold) {
    if (history.length === 0) {
        return `<p class="empty-note">Пока нет результатов. <a href="#/quiz">Пройди первый тест →</a></p>`;
    }
    const items = [...history].reverse();
    const bars = items.map(item => `
        <div class="chart-col" tabindex="0"
             data-tip="${escapeHtml(item.pattern_name)} — ${item.correct}/${item.total} (${percent(item.score)}) · ${formatDate(item.created_at)}">
            <div class="chart-bar ${item.passed ? "passed" : ""}" style="height:${Math.max(item.score * 100, 2)}%"></div>
            <span class="chart-x">${percent(item.score)}</span>
        </div>
    `).join("");

    return `
        <div class="chart" role="img" aria-label="Результаты последних тестов, подробности в таблице ниже">
            <div class="chart-grid">
                <span style="bottom:100%">100%</span>
                <span style="bottom:50%">50%</span>
                <span style="bottom:0">0%</span>
            </div>
            <div class="chart-threshold" style="bottom:${threshold * 100}%"><span>ПОРОГ ${percent(threshold)}</span></div>
            <div class="chart-bars">${bars}</div>
            <div class="chart-tooltip" hidden></div>
        </div>
    `;
}

function historyTable(history) {
    if (history.length === 0) return "";
    return `
        <div class="table-wrap">
            <table class="data-table">
                <caption class="visually-hidden">История тестов</caption>
                <thead><tr><th>Тест</th><th>Результат</th><th>Статус</th><th>Дата</th></tr></thead>
                <tbody>
                    ${history.map(item => `
                        <tr>
                            <td>${item.pattern_slug
                                ? `<a href="#/quiz/${encodeURIComponent(item.pattern_slug)}">${escapeHtml(item.pattern_name)}</a>`
                                : escapeHtml(item.pattern_name)}</td>
                            <td class="num">${item.correct}/${item.total} · ${percent(item.score)}</td>
                            <td>${item.passed ? `<span class="badge badge--good">✓ пройден</span>` : `<span class="badge badge--bad">✕ не пройден</span>`}</td>
                            <td class="num">${formatDate(item.created_at)}</td>
                        </tr>
                    `).join("")}
                </tbody>
            </table>
        </div>
    `;
}

const ACTIVITY_ICONS = { studied: "◈", quiz: "⚡", mastered: "★" };

function activityFeed(activity) {
    if (activity.length === 0) return `<p class="empty-note">Журнал пуст — открой любую карточку в каталоге.</p>`;
    return `
        <ul class="activity-feed">
            ${activity.map(item => `
                <li class="activity-${escapeHtml(item.kind)}">
                    <span class="activity-icon" aria-hidden="true">${ACTIVITY_ICONS[item.kind] || "•"}</span>
                    <span class="activity-text">${escapeHtml(item.message)}</span>
                    <time>${formatDate(item.created_at)}</time>
                </li>
            `).join("")}
        </ul>
    `;
}

function render(data) {
    const recommendation = data.recommendation
        ? `
            <div class="panel recommendation">
                <div>
                    <div class="panel-label">// СЛЕДУЮЩИЙ ШАГ</div>
                    <h3>${escapeHtml(data.recommendation.name)}</h3>
                    <p>${escapeHtml(data.recommendation.reason)}</p>
                </div>
                ${data.recommendation.action === "quiz"
                    ? `<a class="btn btn-primary" href="#/quiz/${encodeURIComponent(data.recommendation.slug)}">ПРОЙТИ ТЕСТ →</a>`
                    : `<a class="btn btn-primary" href="#/pattern/${encodeURIComponent(data.recommendation.slug)}">ОТКРЫТЬ В КАТАЛОГЕ →</a>`}
            </div>`
        : `<div class="panel recommendation done"><h3>★ Все паттерны освоены!</h3></div>`;

    root().innerHTML = `
        <div class="stat-grid">
            ${statTile("ИЗУЧЕНО", `${data.studied}<small>/${data.total_patterns}</small>`, "изученных паттернов")}
            ${statTile("ОСВОЕНО", percent(data.completion), `${data.mastered} из ${data.total_patterns} паттернов`)}
            ${statTile("ТЕСТЫ", `${data.quizzes_passed}<small>/${data.quiz_attempts}</small>`, "пройдено / всего попыток")}
            ${statTile("СРЕДНИЙ БАЛЛ", percent(data.average_score), `лучший — ${percent(data.best_score)}`)}
        </div>

        ${recommendation}

        <div class="dash-grid">
            <section class="panel">
                <div class="panel-label">// ПРОГРЕСС ПО КАТЕГОРИЯМ</div>
                <div class="legend">
                    <span><i class="legend-mastered"></i>Освоено</span>
                    <span><i class="legend-studied"></i>Изучено</span>
                    <span><i class="legend-rest"></i>Не начато</span>
                </div>
                ${data.categories.map(categoryRow).join("")}
            </section>

            <section class="panel">
                <div class="panel-label">// ЖУРНАЛ АКТИВНОСТИ</div>
                ${activityFeed(data.activity)}
            </section>
        </div>

        <section class="panel">
            <div class="panel-label">// ПОСЛЕДНИЕ РЕЗУЛЬТАТЫ ТЕСТОВ</div>
            ${historyChart(data.history, data.pass_threshold)}
            ${historyTable(data.history)}
        </section>

        <div class="danger-zone">
            <button class="btn btn-danger" type="button" data-action="reset">СБРОСИТЬ ПРОГРЕСС</button>
        </div>
    `;

    bindChartTooltip();
    root().querySelector('[data-action="reset"]').addEventListener("click", resetProgress);
}

function bindChartTooltip() {
    const chart = root().querySelector(".chart");
    if (!chart) return;
    const tooltip = chart.querySelector(".chart-tooltip");

    const show = column => {
        tooltip.textContent = column.dataset.tip;
        tooltip.hidden = false;
        const chartBox = chart.getBoundingClientRect();
        const box = column.getBoundingClientRect();
        const left = Math.min(Math.max(box.left - chartBox.left + box.width / 2, 90), chartBox.width - 90);
        tooltip.style.left = `${left}px`;
    };
    const hide = () => { tooltip.hidden = true; };

    chart.querySelectorAll(".chart-col").forEach(column => {
        column.addEventListener("mouseenter", () => show(column));
        column.addEventListener("focus", () => show(column));
        column.addEventListener("mouseleave", hide);
        column.addEventListener("blur", hide);
    });
}

async function resetProgress() {
    if (!confirm("Сбросить весь прогресс и историю тестов? Это действие нельзя отменить.")) return;
    try {
        await api.resetProgress();
        toast("Прогресс сброшен", "info");
        initDashboard();
    } catch (error) {
        toast(error.message, "error");
    }
}

export async function initDashboard() {
    root().innerHTML = loadingBlock();
    try {
        render(await api.dashboard());
    } catch (error) {
        root().innerHTML = errorBlock(error);
        root().querySelector('[data-action="retry"]').addEventListener("click", initDashboard);
    }
}
