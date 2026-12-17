// ========================================
// PATTERN COMPARISON: table of criteria, pros/cons, alternatives, scenarios
// ========================================

import { api } from "../api.js";
import { errorBlock, escapeHtml, loadingBlock } from "../utils.js";
import { list, patternIndex, patternLink, revealActiveTab, tabs } from "./shared.js";

const root = () => document.getElementById("compareRoot");

let comparisons = null;
let index = null;
let selected = null;
const details = new Map(); // slug -> pattern detail (with analysis)

async function loadDetails(slugs) {
    await Promise.all(slugs.filter(slug => !details.has(slug)).map(async slug => {
        details.set(slug, await api.pattern(slug));
    }));
}

function renderTable(comparison) {
    const head = comparison.patterns.map(slug => `<th scope="col">${patternLink(slug, index)}</th>`).join("");
    const rows = comparison.criteria.map(criterion => `
        <tr>
            <th scope="row">${escapeHtml(criterion.name)}</th>
            ${criterion.values.map(value => `<td>${escapeHtml(value)}</td>`).join("")}
        </tr>`).join("");
    return `
        <div class="table-scroll">
            <table class="compare-table">
                <thead><tr><th scope="col">КРИТЕРИЙ</th>${head}</tr></thead>
                <tbody>${rows}</tbody>
            </table>
        </div>`;
}

function renderAnalysis(comparison) {
    return `
        <div class="compare-analysis" style="--n: ${comparison.patterns.length}">
            ${comparison.patterns.map(slug => {
                const analysis = details.get(slug)?.analysis || {};
                return `
                    <article class="analysis-card">
                        <h4>${patternLink(slug, index)}</h4>
                        <div class="analysis-pros"><h5>+ ПЛЮСЫ</h5>${list(analysis.pros || [])}</div>
                        <div class="analysis-cons"><h5>− МИНУСЫ</h5>${list(analysis.cons || [])}</div>
                        ${analysis.alternatives ? `<div class="analysis-alt"><h5>⇄ АЛЬТЕРНАТИВЫ</h5><p>${escapeHtml(analysis.alternatives)}</p></div>` : ""}
                    </article>`;
            }).join("")}
        </div>`;
}

// Scenarios work as a small quiz: pick a pattern, then see the reasoning.
function renderScenarios(comparison) {
    return comparison.scenarios.map((scenario, number) => `
        <article class="scenario" data-scenario="${number}">
            <p class="scenario-text"><span>СИТУАЦИЯ ${number + 1}</span>${escapeHtml(scenario.situation)}</p>
            <div class="scenario-options">
                ${comparison.patterns.map(slug => `
                    <button type="button" class="scenario-option" data-choice="${escapeHtml(slug)}">
                        ${escapeHtml(index.get(slug)?.name || slug)}
                    </button>`).join("")}
            </div>
            <p class="scenario-answer" hidden>
                <strong>${escapeHtml(index.get(scenario.choice)?.name || scenario.choice)}:</strong>
                ${escapeHtml(scenario.why)}
            </p>
        </article>`).join("");
}

function renderDetail(comparison) {
    return `
        <article class="panel learn-panel" role="tabpanel">
            <div class="panel-label">// PATTERN COMPARISON</div>
            <h3>${escapeHtml(comparison.title)}</h3>
            <p class="learn-lead">${escapeHtml(comparison.question)}</p>
            ${renderTable(comparison)}
            <h4 class="learn-subtitle">// ПЛЮСЫ, МИНУСЫ И АЛЬТЕРНАТИВЫ</h4>
            ${renderAnalysis(comparison)}
            <h4 class="learn-subtitle">// ЧТО ВЫБРАТЬ? ПРОВЕРЬ СЕБЯ</h4>
            ${renderScenarios(comparison)}
            <div class="verdict"><span>ВЫВОД</span>${escapeHtml(comparison.verdict)}</div>
        </article>`;
}

async function select(slug) {
    selected = slug;
    const comparison = comparisons.find(c => c.slug === slug) ?? comparisons[0];
    root().querySelectorAll(".arch-tab").forEach(tab => {
        const active = tab.dataset.select === comparison.slug;
        tab.classList.toggle("active", active);
        tab.setAttribute("aria-selected", String(active));
    });
    const detail = root().querySelector("#compareDetail");
    detail.innerHTML = loadingBlock("ЗАГРУЗКА СРАВНЕНИЯ");
    try {
        await loadDetails(comparison.patterns);
        detail.innerHTML = renderDetail(comparison);
    } catch (error) {
        detail.innerHTML = errorBlock(error);
    }
}

function answer(button) {
    const card = button.closest(".scenario");
    const comparison = comparisons.find(c => c.slug === selected);
    const scenario = comparison.scenarios[Number(card.dataset.scenario)];
    card.querySelectorAll(".scenario-option").forEach(option => {
        option.disabled = true;
        option.classList.toggle("correct", option.dataset.choice === scenario.choice);
        option.classList.toggle("wrong", option === button && option.dataset.choice !== scenario.choice);
    });
    card.querySelector(".scenario-answer").hidden = false;
}

export async function initCompare(param) {
    if (!comparisons) {
        root().innerHTML = loadingBlock("ЗАГРУЗКА СРАВНЕНИЙ");
        try {
            [comparisons, index] = await Promise.all([api.comparisons(), patternIndex()]);
        } catch (error) {
            root().innerHTML = errorBlock(error);
            root().querySelector('[data-action="retry"]')?.addEventListener("click", () => initCompare(param));
            return;
        }
        root().addEventListener("click", event => {
            const tab = event.target.closest("[data-select]");
            if (tab) location.hash = `#/compare/${tab.dataset.select}`;
            const option = event.target.closest(".scenario-option");
            if (option) answer(option);
        });
    }
    root().innerHTML = `
        <p class="arch-intro">Похожие паттерны решают разные задачи. Сравни их по критериям, посмотри плюсы
        и минусы, а затем проверь себя на ситуациях из практики.</p>
        ${tabs(comparisons, param || comparisons[0].slug, "Сравнения паттернов")}
        <div id="compareDetail"></div>`;
    revealActiveTab(root());
    await select(param || comparisons[0].slug);
}
