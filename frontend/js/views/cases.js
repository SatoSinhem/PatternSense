// ========================================
// PRACTICAL CASES: context, problem, solution, UML and code
// ========================================

import { api } from "../api.js";
import { renderUml, UML_LEGEND } from "../uml.js";
import { errorBlock, escapeHtml, highlightPython, loadingBlock } from "../utils.js";
import { list, patternIndex, patternLink, principleTags, revealActiveTab, tabs } from "./shared.js";

const root = () => document.getElementById("casesRoot");

let items = null;
let index = null;

function renderDetail(item) {
    return `
        <article class="panel learn-panel" role="tabpanel">
            <div class="panel-label">// CASE STUDY · ${escapeHtml(item.domain.toUpperCase())}</div>
            <h3>${escapeHtml(item.title)}</h3>
            <div class="learn-meta">
                ${item.patterns.map(slug => patternLink(slug, index)).join("")}
                ${principleTags(item.principles)}
                ${item.source ? `<code class="source-tag">${escapeHtml(item.source)}</code>` : ""}
            </div>

            <p class="learn-lead">${escapeHtml(item.context)}</p>
            <div class="psb-grid">
                <div><h4>ПРОБЛЕМА</h4><p>${escapeHtml(item.problem)}</p></div>
                <div class="psb-wide"><h4>РЕШЕНИЕ</h4><p>${escapeHtml(item.solution)}</p></div>
            </div>

            <h4 class="learn-subtitle">// UML: ДИАГРАММА КЛАССОВ</h4>
            <div class="uml-scroll">${renderUml(item.uml, item.title)}</div>
            ${UML_LEGEND}

            <figure class="snippet">
                <figcaption><span>РЕАЛИЗАЦИЯ</span><code>python</code></figcaption>
                <pre><code>${highlightPython(item.code)}</code></pre>
            </figure>

            <h4 class="learn-subtitle">// ВЫВОДЫ</h4>
            ${list(item.takeaways)}
        </article>`;
}

export async function initCases(param) {
    if (!items) {
        root().innerHTML = loadingBlock("ЗАГРУЗКА КЕЙСОВ");
        try {
            [items, index] = await Promise.all([api.cases(), patternIndex()]);
        } catch (error) {
            root().innerHTML = errorBlock(error);
            root().querySelector('[data-action="retry"]')?.addEventListener("click", () => initCases(param));
            return;
        }
        root().addEventListener("click", event => {
            const tab = event.target.closest("[data-select]");
            if (tab) location.hash = `#/cases/${tab.dataset.select}`;
        });
    }
    const item = items.find(i => i.slug === param) ?? items[0];
    root().innerHTML = `
        <p class="arch-intro">Разбор практических ситуаций: два кейса — из кода PatternSense, один — анализ
        модуля logging из стандартной библиотеки Python, один — интеграция платёжных провайдеров.</p>
        ${tabs(items, item.slug, "Практические кейсы")}
        ${renderDetail(item)}`;
    revealActiveTab(root());
}
