// ========================================
// ACCOUNTS
// Registration and login are handled by the backend (/api/auth/*).
// The browser keeps only an HttpOnly session cookie that scripts cannot
// read; passwords are never stored or hashed on the client.
// ========================================

import { api, ApiError, rotateClientId } from "./api.js";

const $ = id => document.getElementById(id);

let user = null;          // { username, created_at } of the signed-in account
let mode = "login";       // "login" | "register" | "delete"

export const currentUser = () => user;

// ------------------------------------------------------------------ modal

const MODES = {
    login: { title: "АВТОРИЗАЦИЯ", submit: "ВОЙТИ →" },
    register: { title: "РЕГИСТРАЦИЯ", submit: "СОЗДАТЬ АККАУНТ →" },
    delete: { title: "УДАЛЕНИЕ АККАУНТА", submit: "УДАЛИТЬ НАВСЕГДА" }
};

function setMode(next) {
    mode = next;
    const isDelete = mode === "delete";
    document.querySelectorAll(".auth-tab").forEach(tab =>
        tab.classList.toggle("active", tab.dataset.mode === mode));
    document.querySelector(".auth-tabs").hidden = isDelete;
    $("usernameField").hidden = isDelete;
    $("confirmField").hidden = mode !== "register";
    $("authPassword").autocomplete = mode === "login" ? "current-password" : (isDelete ? "current-password" : "new-password");
    $("authSubmit").textContent = MODES[mode].submit;
    $("authSubmit").classList.toggle("danger", isDelete);
    $("authTitle").textContent = MODES[mode].title;
    $("authNote").textContent = isDelete
        ? "// Аккаунт, прогресс и история тестов будут удалены с сервера без возможности восстановления."
        : "// Пароль хранится на сервере только в виде хеша PBKDF2-SHA512 с солью. Гостевой прогресс сохранится после регистрации.";
    $("authError").textContent = "";
}

export function openAuth(next = "login") {
    $("authForm").reset();
    setMode(next);
    $("authOverlay").classList.add("open");
    $("authOverlay").setAttribute("aria-hidden", "false");
    document.body.classList.add("modal-open");
    setTimeout(() => (mode === "delete" ? $("authPassword") : $("authUsername")).focus(), 60);
}

function closeAuth() {
    $("authOverlay").classList.remove("open");
    $("authOverlay").setAttribute("aria-hidden", "true");
    document.body.classList.remove("modal-open");
}

// Quick checks for instant feedback; the server validates everything again.
function validate(name, password) {
    if (mode === "delete") return password ? "" : "ВВЕДИТЕ ПАРОЛЬ ДЛЯ ПОДТВЕРЖДЕНИЯ";
    if (!/^[A-Za-z0-9_-]{3,20}$/.test(name)) return "ЛОГИН: 3–20 СИМВОЛОВ (A–Z, 0–9, _ , -)";
    if (mode === "register") {
        if (password.length < 8) return "ПАРОЛЬ: МИНИМУМ 8 СИМВОЛОВ";
        if (password !== $("authConfirm").value) return "ПАРОЛИ НЕ СОВПАДАЮТ";
    } else if (!password) {
        return "ВВЕДИТЕ ПАРОЛЬ";
    }
    return "";
}

async function submit(event) {
    event.preventDefault();
    const name = $("authUsername").value.trim();
    const password = $("authPassword").value;
    const problem = validate(name, password);
    if (problem) {
        $("authError").textContent = problem;
        return;
    }

    $("authSubmit").disabled = true;
    try {
        if (mode === "delete") {
            await api.deleteAccount(password);
            rotateClientId();
            location.hash = "";
        } else {
            await (mode === "register" ? api.register(name, password) : api.login(name, password));
            location.hash = "#/catalog";
        }
        location.reload();
    } catch (error) {
        $("authError").textContent = (error instanceof ApiError ? error.message : "Ошибка запроса").toUpperCase();
    } finally {
        $("authSubmit").disabled = false;
    }
}

// ---------------------------------------------------------------- profile

export async function renderProfile() {
    if (!user) return;
    $("profileName").textContent = user.username;
    $("profileAvatar").textContent = user.username[0].toUpperCase();
    $("profileSince").textContent = "// В СИСТЕМЕ С " + new Date(user.created_at).toLocaleDateString("ru-RU");

    const [items, progress] = await Promise.all([api.patterns(), api.progress()]);
    const done = new Set(progress.items.map(record => record.pattern_slug));
    const groups = [
        ["creational", "ПОРОЖДАЮЩИЕ", "cyan"],
        ["structural", "СТРУКТУРНЫЕ", "pink"],
        ["behavioral", "ПОВЕДЕНЧЕСКИЕ", "purple"]
    ];
    $("catGrid").innerHTML = groups.map(([key, label, color]) => {
        const group = items.filter(p => p.category === key);
        const count = group.filter(p => done.has(p.slug)).length;
        return `<div class="cat-card" style="--c: var(--${color})"><div class="cat-label">${label}</div>
            <div class="cat-count">${count}<span> / ${group.length}</span></div>
            <div class="stat-bar"><div style="width:${group.length ? count / group.length * 100 : 0}%"></div></div></div>`;
    }).join("");
    $("profileChips").replaceChildren(...items.map(p => {
        const chip = document.createElement("a");
        chip.className = "pattern-chip" + (done.has(p.slug) ? " done" : "");
        chip.href = "#/pattern/" + encodeURIComponent(p.slug);
        chip.textContent = (done.has(p.slug) ? "✓ " : "") + p.name;
        return chip;
    }));
}

// ------------------------------------------------------------------- init

export async function initAuth() {
    try {
        user = await api.me();
    } catch {
        user = null; // backend unavailable: the views show their own errors
    }

    if (user) {
        $("authBtn").textContent = "◈ " + user.username;
        $("authBtn").classList.add("logged");
        document.querySelectorAll('[data-view="home"] a[href="#/catalog"]').forEach(a => {
            a.textContent = "ПЕРЕЙТИ В ПРОФИЛЬ →";
        });
    }

    $("authBtn").addEventListener("click", () => (user ? (location.hash = "#/catalog") : openAuth()));
    $("authClose").addEventListener("click", closeAuth);
    $("authOverlay").addEventListener("mousedown", e => { if (e.target === $("authOverlay")) closeAuth(); });
    document.addEventListener("keydown", e => { if (e.key === "Escape") closeAuth(); });
    document.querySelectorAll(".auth-tab").forEach(tab => tab.addEventListener("click", () => setMode(tab.dataset.mode)));
    $("authForm").addEventListener("submit", submit);

    $("logoutBtn").addEventListener("click", async () => {
        await api.logout().catch(() => {});
        // A new guest id: the next visitor of this browser starts clean.
        rotateClientId();
        location.hash = "";
        location.reload();
    });
    $("resetBtn").addEventListener("click", async () => {
        if (!confirm("Сбросить весь прогресс этого аккаунта?")) return;
        await api.resetProgress();
        location.reload();
    });
    $("deleteAccountBtn").addEventListener("click", () => openAuth("delete"));
}
