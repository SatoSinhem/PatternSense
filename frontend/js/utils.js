// ========================================
// HELPERS
// ========================================

export function escapeHtml(value) {
    return String(value ?? "")
        .replace(/&/g, "&amp;")
        .replace(/</g, "&lt;")
        .replace(/>/g, "&gt;")
        .replace(/"/g, "&quot;")
        .replace(/'/g, "&#39;");
}

const PY_KEYWORDS = "class|def|return|if|elif|else|for|while|in|is|not|import|from|None|True|False|pass|as|and|or|with|try|except|finally|raise|lambda|yield|self|cls|super|async|await";
const PY_BUILTINS = "print|type|range|len|iter|next|isinstance|list|dict|set|tuple|str|int|float|max|min|sum|any|all|sorted|enumerate|staticmethod|classmethod|property|abstractmethod|deepcopy";

const TOKEN_RE = new RegExp(
    String.raw`(#.*|"""[\s\S]*?"""|'''[\s\S]*?'''|f?"(?:[^"\\\n]|\\.)*"|f?'(?:[^'\\\n]|\\.)*'|@\w+|\b(?:${PY_KEYWORDS})\b|\b(?:${PY_BUILTINS})\b|\b[A-Z][A-Za-z0-9_]*\b|\b\d+(?:\.\d+)?\b)`,
    "g"
);

// Minimal Python syntax highlighting. The code is escaped token by token,
// so no HTML from the data is ever interpreted.
export function highlightPython(code) {
    let html = "";
    let last = 0;
    for (const match of code.matchAll(TOKEN_RE)) {
        const token = match[0];
        html += escapeHtml(code.slice(last, match.index));
        html += `<span class="${tokenClass(token)}">${escapeHtml(token)}</span>`;
        last = match.index + token.length;
    }
    return html + escapeHtml(code.slice(last));
}

function tokenClass(token) {
    if (token.startsWith("#")) return "code-comment";
    if (/^f?["']/.test(token)) return "code-string";
    if (token.startsWith("@")) return "code-decorator";
    if (/^\d/.test(token)) return "code-number";
    if (new RegExp(`^(?:${PY_KEYWORDS})$`).test(token)) return "code-keyword";
    if (new RegExp(`^(?:${PY_BUILTINS})$`).test(token)) return "code-function";
    return "code-class";
}

export function debounce(fn, delay = 250) {
    let timer;
    return (...args) => {
        clearTimeout(timer);
        timer = setTimeout(() => fn(...args), delay);
    };
}

export function percent(value) {
    return `${Math.round((value || 0) * 100)}%`;
}

export function formatDate(iso) {
    // The backend stores UTC; SQLite drops the timezone, so add it back.
    const date = new Date(/[zZ]|[+-]\d\d:\d\d$/.test(iso) ? iso : `${iso}Z`);
    return date.toLocaleString("ru-RU", {
        day: "2-digit",
        month: "2-digit",
        hour: "2-digit",
        minute: "2-digit"
    });
}

export function plural(n, one, few, many) {
    const mod10 = n % 10;
    const mod100 = n % 100;
    if (mod10 === 1 && mod100 !== 11) return one;
    if (mod10 >= 2 && mod10 <= 4 && (mod100 < 12 || mod100 > 14)) return few;
    return many;
}

export function toast(message, type = "info") {
    const stack = document.getElementById("toastStack");
    const item = document.createElement("div");
    item.className = `toast toast--${type}`;
    item.textContent = message;
    stack.appendChild(item);
    setTimeout(() => item.classList.add("toast--hide"), 3200);
    setTimeout(() => item.remove(), 3700);
}

export function errorBlock(error, retryLabel = "ПОВТОРИТЬ") {
    return `
        <div class="error-panel" role="alert">
            <div class="error-code">[ ERROR ${error.status || "NET"} ]</div>
            <p>${escapeHtml(error.message)}</p>
            <button class="btn btn-secondary" type="button" data-action="retry">${retryLabel}</button>
        </div>
    `;
}

export function loadingBlock(text = "ЗАГРУЗКА ДАННЫХ") {
    return `<div class="loading" role="status"><span class="loader"></span>${text}…</div>`;
}
