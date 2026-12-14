// ========================================
// API CLIENT
// All requests to the backend go through this module.
// ========================================

const API_BASE = "/api";
const CLIENT_KEY = "patternSenseClientId";

export class ApiError extends Error {
    constructor(message, status) {
        super(message);
        this.name = "ApiError";
        this.status = status;
    }
}

function createClientId() {
    if (crypto.randomUUID) return crypto.randomUUID();
    // Fallback for old browsers / insecure contexts.
    return "10000000-1000-4000-8000-100000000000".replace(/[018]/g, c =>
        (c ^ (crypto.getRandomValues(new Uint8Array(1))[0] & (15 >> (c / 4)))).toString(16)
    );
}

// Anonymous learner id: generated once and stored in the browser.
export function getClientId() {
    let id = null;
    try {
        id = localStorage.getItem(CLIENT_KEY);
    } catch { /* storage disabled */ }

    if (!id || !/^[0-9a-f-]{36}$/i.test(id)) {
        id = createClientId();
        try {
            localStorage.setItem(CLIENT_KEY, id);
        } catch { /* storage disabled */ }
    }
    return id;
}

async function request(path, { method = "GET", body, params } = {}) {
    const url = new URL(API_BASE + path, window.location.origin);
    Object.entries(params || {}).forEach(([key, value]) => {
        if (value !== undefined && value !== null && value !== "") {
            url.searchParams.set(key, value);
        }
    });

    let response;
    try {
        response = await fetch(url, {
            method,
            headers: {
                "Content-Type": "application/json",
                "X-Client-Id": getClientId()
            },
            body: body ? JSON.stringify(body) : undefined
        });
    } catch {
        throw new ApiError("Сервер недоступен. Запусти backend (см. README).", 0);
    }

    const data = await response.json().catch(() => null);
    if (!response.ok) {
        // No JSON "detail" means the answer did not come from the PatternSense API,
        // e.g. the page was opened with another static server.
        const message = data?.detail
            || "API не отвечает. Запусти сайт через backend: uvicorn app.main:app (см. README).";
        throw new ApiError(message, response.status);
    }
    return data;
}

export const api = {
    health: () => request("/health"),

    patterns: ({ q, mode, category, status } = {}) =>
        request("/patterns", { params: { q, mode, category, status } }),
    pattern: slug => request(`/patterns/${encodeURIComponent(slug)}`),
    categories: () => request("/patterns/categories"),

    quiz: ({ pattern, category, size } = {}) =>
        request("/quiz", { params: { pattern, category, size } }),
    submitQuiz: (patternSlug, answers) =>
        request("/quiz/submit", {
            method: "POST",
            body: { pattern_slug: patternSlug || null, answers }
        }),

    progress: () => request("/progress"),
    markStudied: slug => request(`/progress/${encodeURIComponent(slug)}`, { method: "POST" }),
    resetProgress: () => request("/progress", { method: "DELETE" }),

    dashboard: () => request("/dashboard"),
    architecture: () => request("/architecture")
};
