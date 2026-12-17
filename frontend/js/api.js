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

// New guest identity (after logout, or when the old id now belongs to an account).
export function rotateClientId() {
    try {
        localStorage.setItem(CLIENT_KEY, createClientId());
    } catch { /* storage disabled */ }
}

async function request(path, { method = "GET", body, params, retry = true } = {}) {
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
            body: body ? JSON.stringify(body) : undefined,
            credentials: "same-origin" // send the HttpOnly session cookie
        });
    } catch {
        throw new ApiError("Сервер недоступен. Запусти backend (см. README).", 0);
    }

    const data = await response.json().catch(() => null);

    // The stored guest id was claimed by an account whose session has ended:
    // continue as a fresh guest instead of failing every request.
    if (response.status === 401 && retry && !path.startsWith("/auth")) {
        rotateClientId();
        return request(path, { method, body, params, retry: false });
    }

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

    me: () => request("/auth/me"),
    register: (username, password) =>
        request("/auth/register", { method: "POST", body: { username, password } }),
    login: (username, password) =>
        request("/auth/login", { method: "POST", body: { username, password } }),
    logout: () => request("/auth/logout", { method: "POST" }),
    deleteAccount: password => request("/auth/me", { method: "DELETE", body: { password } }),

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
    architecture: () => request("/architecture"),
    architecturePrinciples: () => request("/architecture/principles"),
    architectureDecisions: () => request("/architecture/decisions"),

    comparisons: () => request("/learn/comparisons"),
    refactorings: () => request("/learn/refactorings"),
    cases: () => request("/learn/cases")
};
