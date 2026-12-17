// ========================================
// REFACTORING LAB: before/after code with the problems and SOLID principles
// ========================================

import { api } from "../api.js";
import { errorBlock, escapeHtml, highlightPython, loadingBlock } from "../utils.js";
import { PRINCIPLES, list, patternIndex, patternLink, principleTags, revealActiveTab, tabs } from "./shared.js";

const root = () => document.getElementById("refactoringRoot");

let items = null;
let index = null;

function renderDetail(item) {
    const principles = item.principles
        .map(p => `<li><strong>${escapeHtml(p)}</strong> — ${escapeHtml(PRINCIPLES[p] || "")}</li>`).join("");
    return `
        <article class="panel learn-panel" role="tabpanel">
            <div class="panel-label">// REFACTORING LAB</div>
            <h3>${escapeHtml(item.title)}</h3>
            <div class="learn-meta">
                ${item.pattern ? patternLink(item.pattern, index) : ""}
                ${principleTags(item.principles)}
                <span class="smell-tag" title="Code smell по М. Фаулеру">⚠ ${escapeHtml(item.smell)}</span>
                ${item.source ? `<code class="source-tag">${escapeHtml(item.source)}</code>` : ""}
            </div>

            <h4 class="learn-subtitle">// АРХИТЕКТУРНЫЕ ПРОБЛЕМЫ</h4>
            ${list(item.problems)}

            <div class="before-after">
                <figure class="snippet snippet--before">
                    <figcaption><span>✕ ДО</span><code>before.py</code></figcaption>
                    <pre><code>${highlightPython(item.before)}</code></pre>
                </figure>
                <figure class="snippet snippet--after">
                    <figcaption><span>✓ ПОСЛЕ</span><code>after.py</code></figcaption>
                    <pre><code>${highlightPython(item.after)}</code></pre>
                </figure>
            </div>

            <div class="psb-grid">
                <div><h4>ЧТО СДЕЛАНО</h4><p>${escapeHtml(item.explanation)}</p></div>
                <div><h4>РЕЗУЛЬТАТ</h4><p>${escapeHtml(item.result)}</p></div>
                <div><h4>ПРИНЦИПЫ</h4><ul class="learn-list">${principles}</ul></div>
            </div>
        </article>`;
}

export async function initRefactoring(param) {
    if (!items) {
        root().innerHTML = loadingBlock("ЗАГРУЗКА ПРИМЕРОВ");
        try {
            [items, index] = await Promise.all([api.refactorings(), patternIndex()]);
        } catch (error) {
            root().innerHTML = errorBlock(error);
            root().querySelector('[data-action="retry"]')?.addEventListener("click", () => initRefactoring(param));
            return;
        }
        root().addEventListener("click", event => {
            const tab = event.target.closest("[data-select]");
            if (tab) location.hash = `#/refactoring/${tab.dataset.select}`;
        });
    }
    const item = items.find(i => i.slug === param) ?? items[0];
    root().innerHTML = `
        <p class="arch-intro">${items.length} примеров рефакторинга «до → после». Большинство взяты из истории
        самого PatternSense: путь к файлу показывает, где лежит итоговый код. Все примеры запускаются
        и проверяются автотестами.</p>
        ${tabs(items, item.slug, "Примеры рефакторинга")}
        ${renderDetail(item)}`;
    revealActiveTab(root());
}
