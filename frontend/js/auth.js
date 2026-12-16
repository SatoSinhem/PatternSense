// Локальные аккаунты (localStorage). У каждого свой X-Client-Id, поэтому прогресс раздельный.
import { api, getClientId } from "./api.js";
const USERS = "patternSenseUsers", SESSION = "patternSenseSession", CLIENT = "patternSenseClientId";
const $ = id => document.getElementById(id);
const users = () => { try { return JSON.parse(localStorage.getItem(USERS)) || {}; } catch { return {}; } };
export const currentUser = () => users()[localStorage.getItem(SESSION)] || null;
function randomSalt() {
    const bytes = new Uint8Array(16);

    if (window.crypto && crypto.getRandomValues) {
        crypto.getRandomValues(bytes);
    } else {
        bytes.forEach((_, i) => bytes[i] = Math.floor(Math.random() * 256));
    }

    return [...bytes].map(b => b.toString(16).padStart(2, "0")).join("");
}

async function hashPassword(password, salt) {
    const encoder = new TextEncoder();

    if (window.crypto && crypto.subtle) {
        const key = await crypto.subtle.importKey(
            "raw", encoder.encode(password), "PBKDF2", false, ["deriveBits"]
        );

        const bits = await crypto.subtle.deriveBits(
            {
                name: "PBKDF2",
                salt: encoder.encode(salt),
                iterations: 100000,
                hash: "SHA-256"
            },
            key,
            256
        );

        return [...new Uint8Array(bits)]
            .map(b => b.toString(16).padStart(2, "0"))
            .join("");
    }

    // fallback for very old / insecure contexts
    let h = 5381;
    for (const b of encoder.encode(salt + ":" + password)) {
        h = ((h << 5) + h + b) >>> 0;
    }
    return "f" + h.toString(16);
}


let mode = "login";
function setMode(next) {
    mode = next;
    const reg = mode === "register";
    document.querySelectorAll(".auth-tab").forEach(t => t.classList.toggle("active", t.dataset.mode === mode));
    $("confirmField").hidden = !reg;
    $("authSubmit").textContent = reg ? "СОЗДАТЬ АККАУНТ →" : "ВОЙТИ →";
    $("authTitle").textContent = reg ? "РЕГИСТРАЦИЯ" : "АВТОРИЗАЦИЯ";
    $("authError").textContent = "";
}
export function openAuth(next = "login") {
    $("authForm").reset();
    setMode(next);
    $("authOverlay").classList.add("open");
    $("authOverlay").setAttribute("aria-hidden", "false");
    document.body.classList.add("modal-open");
    setTimeout(() => $("authUsername").focus(), 60);
}
function closeAuth() {
    $("authOverlay").classList.remove("open");
    $("authOverlay").setAttribute("aria-hidden", "true");
    document.body.classList.remove("modal-open");
}
async function submit(event) {
    event.preventDefault();
    const name = $("authUsername").value.trim(), password = $("authPassword").value;
    const id = name.toLowerCase(), all = users(), fail = text => { $("authError").textContent = text; };
    if (!/^[A-Za-z0-9_-]{3,20}$/.test(name)) return fail("ЛОГИН: 3–20 СИМВОЛОВ (A–Z, 0–9, _ , -)");
    if (password.length < 6) return fail("ПАРОЛЬ: МИНИМУМ 6 СИМВОЛОВ");
    if (mode === "register") {
        if (password !== $("authConfirm").value) return fail("ПАРОЛИ НЕ СОВПАДАЮТ");
        if (Object.hasOwn(all, id)) return fail("ТАКОЙ ОПЕРАТОР УЖЕ СУЩЕСТВУЕТ");
        // первый аккаунт забирает гостевой прогресс
        if (Object.keys(all).length) localStorage.removeItem(CLIENT);
        const salt = randomSalt();
        all[id] = { name, salt, hash: await hashPassword(password, salt), cid: getClientId(), created: Date.now() };
        localStorage.setItem(USERS, JSON.stringify(all));
    } else if (!Object.hasOwn(all, id) || await hashPassword(password, all[id].salt) !== all[id].hash) {
        return fail("НЕВЕРНЫЙ ЛОГИН ИЛИ ПАРОЛЬ");
    }
    localStorage.setItem(CLIENT, all[id].cid);
    localStorage.setItem(SESSION, id);
    location.hash = "#/catalog";
    location.reload();
}
export async function renderProfile() {
    const user = currentUser();
    if (!user) return;
    $("profileName").textContent = user.name;
    $("profileAvatar").textContent = user.name[0].toUpperCase();
    $("profileSince").textContent = "// В СИСТЕМЕ С " + new Date(user.created).toLocaleDateString("ru-RU");
    const [list, progress] = await Promise.all([api.patterns(), api.progress()]);
    const items = Array.isArray(list) ? list : list.items;
    const records = Array.isArray(progress) ? progress : progress.items || progress.records || [];
    const done = new Set([...items.filter(p => p.progress?.studied), ...records.filter(r => r.studied !== false)]
        .map(p => p.slug || p.pattern_slug));
    const groups = [["creational", "ПОРОЖДАЮЩИЕ", "cyan"], ["structural", "СТРУКТУРНЫЕ", "pink"], ["behavioral", "ПОВЕДЕНЧЕСКИЕ", "purple"]];
    $("catGrid").innerHTML = groups.map(([key, label, color]) => {
        const group = items.filter(p => p.category.toLowerCase() === key);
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
export function initAuth() {
    const user = currentUser();
    if (user) {
        $("authBtn").textContent = "◈ " + user.name;
        $("authBtn").classList.add("logged");
        document.querySelectorAll('[data-view="home"] a[href="#/catalog"]').forEach(a => { a.textContent = "ПЕРЕЙТИ В ПРОФИЛЬ →"; });
    }
    $("authBtn").addEventListener("click", () => currentUser() ? (location.hash = "#/catalog") : openAuth());
    $("authClose").addEventListener("click", closeAuth);
    $("authOverlay").addEventListener("mousedown", e => { if (e.target === $("authOverlay")) closeAuth(); });
    document.addEventListener("keydown", e => { if (e.key === "Escape") closeAuth(); });
    document.querySelectorAll(".auth-tab").forEach(t => t.addEventListener("click", () => setMode(t.dataset.mode)));
    $("authForm").addEventListener("submit", submit);
    $("logoutBtn").addEventListener("click", () => {
        localStorage.removeItem(SESSION);
        localStorage.removeItem(CLIENT);
        location.hash = "";
        location.reload();
    });
    $("resetBtn").addEventListener("click", async () => {
        if (!confirm("Сбросить весь прогресс этого аккаунта?")) return;
        await api.resetProgress();
        location.reload();
    });
}
