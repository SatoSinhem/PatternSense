// ========================================
// ARCHITECTURE VIEW: where the patterns live inside PatternSense
// ========================================

import { api } from "../api.js";
import { errorBlock, escapeHtml, highlightPython, loadingBlock } from "../utils.js";

const root = () => document.getElementById("architectureRoot");

let entries = null;
let selected = "singleton";

// Each node of the diagram lists the patterns it takes part in.
const DIAGRAM = `
    <div class="arch-diagram" aria-label="Схема архитектуры PatternSense">
        <div class="arch-main">
            <div class="arch-node arch-node--client">
                <div class="node-title">BROWSER // FRONTEND</div>
                <div class="node-body">HTML · CSS · ES-модули · hash-роутер</div>
            </div>
            <div class="arch-link"><span>fetch /api/* · X-Client-Id</span></div>

            <div class="arch-node">
                <div class="node-title">ROUTERS // FastAPI</div>
                <div class="node-body">patterns · quiz · progress · architecture<br>Pydantic-валидация, Swagger</div>
            </div>
            <div class="arch-link"><span>Depends()</span></div>

            <div class="arch-node" data-patterns="strategy observer">
                <div class="node-title">SERVICES</div>
                <div class="node-body">
                    PatternService <button type="button" class="tag" data-select="strategy">Strategy</button><br>
                    QuizService · ProgressService <button type="button" class="tag" data-select="observer">publish → Observer</button><br>
                    DashboardService
                </div>
            </div>
            <div class="arch-link"><span>доменные методы</span></div>

            <div class="arch-node" data-patterns="repository">
                <div class="node-title">REPOSITORIES</div>
                <div class="node-body">
                    PatternRepository · ProgressRepository · QuizResultRepository…
                    <button type="button" class="tag" data-select="repository">Repository</button>
                </div>
            </div>
            <div class="arch-link"><span>SQLAlchemy ORM</span></div>

            <div class="arch-node arch-node--db" data-patterns="factory">
                <div class="node-title">SQLITE</div>
                <div class="node-body">
                    patterns.json → PatternCreator → Creational/Structural/BehavioralPattern
                    <button type="button" class="tag" data-select="factory">Factory Method</button>
                </div>
            </div>
        </div>

        <div class="arch-side">
            <div class="arch-node arch-node--side" data-patterns="singleton">
                <div class="node-title">SETTINGS</div>
                <div class="node-body">
                    Один объект конфигурации на всё приложение
                    <button type="button" class="tag" data-select="singleton">Singleton</button>
                </div>
            </div>
            <div class="arch-node arch-node--side" data-patterns="observer">
                <div class="node-title">EVENT BUS</div>
                <div class="node-body">
                    QuizCompleted → ProgressListener, ActivityLogListener
                    <button type="button" class="tag" data-select="observer">Observer</button>
                </div>
            </div>
            <div class="arch-node arch-node--side" data-patterns="strategy">
                <div class="node-title">SEARCH STRATEGIES</div>
                <div class="node-body">
                    NameSearch · FullTextSearch · FuzzySearch · фильтры
                    <button type="button" class="tag" data-select="strategy">Strategy</button>
                </div>
            </div>
        </div>
    </div>
`;

function renderTabs() {
    return `
        <div class="arch-tabs" role="tablist" aria-label="Паттерны в архитектуре">
            ${entries.map(entry => `
                <button type="button" role="tab" class="arch-tab ${entry.key === selected ? "active" : ""}"
                    aria-selected="${entry.key === selected}" data-select="${escapeHtml(entry.key)}">
                    ${escapeHtml(entry.pattern)}
                </button>
            `).join("")}
        </div>
    `;
}

function renderDetail(entry) {
    const snippets = entry.snippets.map(snippet => `
        <figure class="snippet">
            <figcaption>
                <span>${escapeHtml(snippet.title)}</span>
                <code>${escapeHtml(snippet.file)}</code>
            </figcaption>
            <pre><code>${highlightPython(snippet.code)}</code></pre>
        </figure>
    `).join("");

    return `
        <article class="panel arch-detail" role="tabpanel">
            <div class="panel-label">// ${escapeHtml(entry.layer)}</div>
            <h3>${escapeHtml(entry.pattern)}</h3>
            <div class="psb-grid">
                <div><h4>ПРОБЛЕМА</h4><p>${escapeHtml(entry.problem)}</p></div>
                <div><h4>РЕШЕНИЕ</h4><p>${escapeHtml(entry.solution)}</p></div>
                <div><h4>ВЫГОДА</h4><p>${escapeHtml(entry.benefit)}</p></div>
            </div>
            <h4 class="snippets-title">// РЕАЛЬНЫЙ КОД ИЗ РЕПОЗИТОРИЯ</h4>
            ${snippets}
        </article>
    `;
}

function render() {
    const entry = entries.find(e => e.key === selected) ?? entries[0];

    root().innerHTML = `
        <p class="arch-intro">
            Нажми на метку паттерна на схеме или на вкладку ниже. Фрагменты кода сервер читает
            из исходников во время работы (<code>inspect.getsource</code>), поэтому здесь всегда
            показан актуальный код.
        </p>
        ${DIAGRAM}
        ${renderTabs()}
        <div id="archDetail">${renderDetail(entry)}</div>
    `;
    highlightNodes();
}

function highlightNodes() {
    root().querySelectorAll(".arch-node").forEach(node => {
        const patterns = (node.dataset.patterns || "").split(" ");
        node.classList.toggle("active", patterns.includes(selected));
    });
    root().querySelectorAll("[data-select]").forEach(button => {
        const active = button.dataset.select === selected;
        button.classList.toggle("active", active);
        if (button.classList.contains("arch-tab")) button.setAttribute("aria-selected", String(active));
    });
}

function select(key, scroll) {
    selected = key;
    const entry = entries.find(e => e.key === key);
    root().querySelector("#archDetail").innerHTML = renderDetail(entry);
    highlightNodes();
    if (scroll) root().querySelector(".arch-tabs").scrollIntoView({ behavior: "smooth", block: "start" });
}

export async function initArchitecture() {
    if (!entries) {
        root().innerHTML = loadingBlock("ЗАГРУЗКА СХЕМЫ");
        try {
            entries = await api.architecture();
        } catch (error) {
            root().innerHTML = errorBlock(error);
            root().querySelector('[data-action="retry"]').addEventListener("click", initArchitecture);
            return;
        }
        root().addEventListener("click", event => {
            const button = event.target.closest("[data-select]");
            if (button) select(button.dataset.select, button.classList.contains("tag"));
        });
    }
    render();
}
