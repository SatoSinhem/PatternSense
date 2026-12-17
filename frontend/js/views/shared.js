// ========================================
// Helpers shared by the learning views (comparison, refactoring, cases)
// ========================================

import { api } from "../api.js";
import { escapeHtml } from "../utils.js";

let catalogue = null;

// slug -> { name, icon, color, category } loaded once per page.
export async function patternIndex() {
    if (!catalogue) {
        const items = await api.patterns();
        catalogue = new Map(items.map(item => [item.slug, item]));
    }
    return catalogue;
}

export function patternLink(slug, index) {
    const pattern = index.get(slug);
    if (!pattern) return `<span class="pattern-pill">${escapeHtml(slug)}</span>`;
    return `<a class="pattern-pill" style="--c: ${escapeHtml(pattern.color)}"
        href="#/pattern/${encodeURIComponent(slug)}">${escapeHtml(pattern.icon)} ${escapeHtml(pattern.name)}</a>`;
}

export function principleTags(principles) {
    return principles.map(p => `<span class="principle-tag" title="${escapeHtml(PRINCIPLES[p] || p)}">${escapeHtml(p)}</span>`).join("");
}

export const PRINCIPLES = {
    SRP: "Single Responsibility — у класса одна причина для изменения",
    OCP: "Open/Closed — открыт для расширения, закрыт для изменения",
    LSP: "Liskov Substitution — наследник заменяет родителя без сюрпризов",
    ISP: "Interface Segregation — узкие интерфейсы вместо «толстых»",
    DIP: "Dependency Inversion — зависимость от абстракций, а не от деталей",
    DRY: "Don't Repeat Yourself — одно знание в одном месте"
};

// Tab strip reused from the Architecture page styles.
export function tabs(items, selected, label) {
    return `
        <div class="arch-tabs learn-tabs" role="tablist" aria-label="${escapeHtml(label)}">
            ${items.map(item => `
                <button type="button" role="tab" class="arch-tab ${item.slug === selected ? "active" : ""}"
                    aria-selected="${item.slug === selected}" data-select="${escapeHtml(item.slug)}">
                    ${escapeHtml(item.title)}
                </button>`).join("")}
        </div>`;
}

export const list = items => `<ul class="learn-list">${items.map(i => `<li>${escapeHtml(i)}</li>`).join("")}</ul>`;

// Keep the selected tab visible when the strip scrolls horizontally (mobile).
export function revealActiveTab(container) {
    const strip = container.querySelector(".learn-tabs");
    const active = strip?.querySelector(".arch-tab.active");
    if (!strip || !active || strip.scrollWidth <= strip.clientWidth) return;
    strip.scrollLeft = active.offsetLeft - strip.offsetLeft - 12;
}
