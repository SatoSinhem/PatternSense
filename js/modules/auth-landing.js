
// 12. AUTH, ACCOUNT & PAGES
// ========================================
// NOTE: this is a front-end only (localStorage) account system.
// It works offline and per-browser. For real cross-device accounts
// replace register/login with calls to a backend (Firebase, Supabase, ...).

const authOverlay  = document.getElementById("authOverlay");
const authBtn      = document.getElementById("authBtn");
const enterBtns    = document.querySelectorAll(".js-enter");
const authForm     = document.getElementById("authForm");
const authUsername = document.getElementById("authUsername");
const authPassword = document.getElementById("authPassword");
const authConfirm  = document.getElementById("authConfirm");
const confirmField = document.getElementById("confirmField");
const authError    = document.getElementById("authError");
const authSubmit   = document.getElementById("authSubmit");
const authTitle    = document.getElementById("authTitle");

const homeView     = document.getElementById("homeView");
const profileView  = document.getElementById("profileView");

let authMode = "login";
let lastFocused = null;
let currentView = null;

// ---------- password hashing ----------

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

// ---------- account actions ----------

function setUser(name) {
    currentUser = name;

    if (name) {
        writeJSON(SESSION_KEY, name);
    } else {
        try { localStorage.removeItem(SESSION_KEY); } catch (e) {}
    }

    loadProgress();
    updateProgress();
    renderCards();
    updateAuthUI();
}

async function registerUser(username, password) {
    const users = getUsers();
    const id = username.toLowerCase();

    if (users[id]) {
        throw new Error("ТАКОЙ ОПЕРАТОР УЖЕ СУЩЕСТВУЕТ");
    }

    const salt = randomSalt();

    users[id] = {
        name: username,
        salt,
        hash: await hashPassword(password, salt),
        created: Date.now()
    };

    if (!writeJSON(USERS_KEY, users)) {
        throw new Error("НЕ УДАЛОСЬ СОХРАНИТЬ АККАУНТ");
    }

    // carry over progress saved before accounts existed
    const oldProgress = readJSON(GUEST_KEY, []);
    if (Array.isArray(oldProgress) && oldProgress.length) {
        writeJSON(progressKeyFor(username), oldProgress);
    }

    setUser(username);
}

async function loginUser(username, password) {
    const account = getUsers()[username.toLowerCase()];

    const ok = account &&
        (await hashPassword(password, account.salt)) === account.hash;

    if (!ok) {
        throw new Error("НЕВЕРНЫЙ ЛОГИН ИЛИ ПАРОЛЬ");
    }

    setUser(account.name);
}

function logoutUser() {
    setUser(null);
    goHome();
}

// ---------- pages (hash routing: "" = home, "#profile" = profile) ----------

function showView(view) {
    if (view !== currentView) {
        currentView = view;

        homeView.hidden = view !== "home";
        profileView.hidden = view !== "profile";
        document.body.dataset.view = view;

        window.scrollTo(0, 0);
    }

    if (view === "profile") renderProfileDash();
}

function route() {
    const wantsProfile = location.hash === "#profile";

    // the profile page is for logged-in operators only
    if (wantsProfile && !currentUser) {
        history.replaceState(null, "", location.pathname + location.search);
        showView("home");
        openAuth("login");
        return;
    }

    showView(wantsProfile ? "profile" : "home");
}

function goProfile() {
    if (location.hash !== "#profile") location.hash = "#profile";
    route();
}

function goHome() {
    if (location.hash) location.hash = "";
    route();
}

window.addEventListener("hashchange", route);

// ---------- profile page ----------

function renderProfileDash() {
    if (!currentUser) return;

    const account = getUsers()[currentUser.toLowerCase()];

    document.getElementById("profileName").textContent = currentUser;
    document.getElementById("profileAvatar").textContent =
        currentUser.charAt(0).toUpperCase();

    document.getElementById("profileSince").textContent =
        account && account.created
            ? "// В СИСТЕМЕ С " +
              new Date(account.created).toLocaleDateString("ru-RU")
            : "";

    // category cards
    const catGrid = document.getElementById("catGrid");
    catGrid.innerHTML = "";

    Object.entries(categories).forEach(([key, config]) => {
        const all = patterns.filter(p => p.category === key);
        const done = all.filter(p => learned.has(p.name)).length;

        const card = document.createElement("div");
        card.className = "cat-card";
        card.style.setProperty("--c", config.color);

        card.innerHTML = `
            <div class="cat-label">${config.label}</div>
            <div class="cat-count">${done}<span> / ${all.length}</span></div>
            <div class="stat-bar">
                <div style="width:${done / all.length * 100}%"></div>
            </div>
        `;

        catGrid.appendChild(card);
    });

    // "my patterns": studied ones are lit, click jumps to the card
    const chips = document.getElementById("profileChips");
    chips.innerHTML = "";

    patterns.forEach(pattern => {
        const isDone = learned.has(pattern.name);

        const chip = document.createElement("button");
        chip.type = "button";
        chip.className = "pattern-chip" + (isDone ? " done" : "");
        chip.style.setProperty("--c", categories[pattern.category].color);
        chip.textContent = (isDone ? "✓ " : "") + pattern.name;

        chip.addEventListener("click", () => showPattern(pattern.name));
        chips.appendChild(chip);
    });
}

function openDatabase() {
    document.getElementById("database")
        .scrollIntoView({ behavior: "smooth" });
}

function showPattern(name) {
    currentFilter = "all";
    currentSearch = name;

    document.getElementById("searchInput").value = name;

    document.querySelectorAll(".filter-btn").forEach(btn => {
        btn.classList.toggle("active", btn.dataset.filter === "all");
    });

    renderCards();
    openDatabase();
}

// ---------- header / modal state ----------

function updateAuthUI() {
    authBtn.textContent = currentUser ? "◈ " + currentUser : "⏻ ВОЙТИ";
    authBtn.classList.toggle("logged", Boolean(currentUser));
    authBtn.setAttribute(
        "aria-label",
        currentUser ? "Профиль: " + currentUser : "Войти в систему"
    );

    enterBtns.forEach(btn => {
        btn.textContent = currentUser
            ? "ПЕРЕЙТИ В ПРОФИЛЬ →"
            : (btn.dataset.guestText || "ВОЙТИ В СИСТЕМУ →");
    });
}

function showError(message, field) {
    authError.textContent = message;

    [authUsername, authPassword, authConfirm]
        .forEach(input => input.classList.remove("invalid"));

    if (field) {
        field.classList.add("invalid");
        field.focus();
    }
}

function setAuthMode(mode) {
    authMode = mode;
    const isRegister = mode === "register";

    document.querySelectorAll(".auth-tab").forEach(tab => {
        const active = tab.dataset.mode === mode;
        tab.classList.toggle("active", active);
        tab.setAttribute("aria-selected", String(active));
    });

    confirmField.hidden = !isRegister;
    authSubmit.textContent = isRegister ? "СОЗДАТЬ АККАУНТ →" : "ВОЙТИ →";

    authPassword.autocomplete = isRegister
        ? "new-password"
        : "current-password";

    authTitle.textContent = isRegister ? "РЕГИСТРАЦИЯ" : "АВТОРИЗАЦИЯ";
    showError("");
}

function openAuth(mode = "login") {
    // already logged in -> the "window" is the profile page
    if (currentUser) {
        goProfile();
        return;
    }

    lastFocused = document.activeElement;

    authForm.reset();
    setAuthMode(mode);

    authOverlay.classList.add("open");
    authOverlay.setAttribute("aria-hidden", "false");
    document.body.classList.add("modal-open");

    setTimeout(() => authUsername.focus(), 60);
}

function closeAuth() {
    authOverlay.classList.remove("open");
    authOverlay.setAttribute("aria-hidden", "true");
    document.body.classList.remove("modal-open");

    if (lastFocused && lastFocused.focus) lastFocused.focus();
}

// ---------- events ----------

authBtn.addEventListener("click", () => openAuth("login"));

enterBtns.forEach(btn => {
    btn.addEventListener("click", event => {
        // logged in -> the link simply goes to #profile
        if (currentUser) return;

        event.preventDefault();
        openAuth(btn.dataset.mode || "login");
    });
});

document.getElementById("authClose")
    .addEventListener("click", closeAuth);

// close on backdrop click (but not when selecting text inside the panel)
authOverlay.addEventListener("mousedown", event => {
    if (event.target === authOverlay) closeAuth();
});

document.querySelectorAll(".auth-tab").forEach(tab => {
    tab.addEventListener("click", () => setAuthMode(tab.dataset.mode));
});

document.getElementById("logoutBtn")
    .addEventListener("click", logoutUser);

document.getElementById("openBaseBtn")
    .addEventListener("click", openDatabase);

document.getElementById("randomBtn")
    .addEventListener("click", randomPattern);

document.getElementById("resetBtn").addEventListener("click", () => {
    if (!confirm("Сбросить весь прогресс этого аккаунта?")) return;

    learned = new Set();
    saveProgress();
    updateProgress();
    renderCards();
});

authForm.addEventListener("submit", async event => {
    event.preventDefault();

    const username = authUsername.value.trim();
    const password = authPassword.value;

    if (!/^[A-Za-z0-9_-]{3,20}$/.test(username)) {
        return showError(
            "ЛОГИН: 3–20 СИМВОЛОВ (A–Z, 0–9, _ , -)",
            authUsername
        );
    }

    if (password.length < 6) {
        return showError("ПАРОЛЬ: МИНИМУМ 6 СИМВОЛОВ", authPassword);
    }

    if (authMode === "register" && password !== authConfirm.value) {
        return showError("ПАРОЛИ НЕ СОВПАДАЮТ", authConfirm);
    }

    authSubmit.disabled = true;
    showError("");

    try {
        if (authMode === "register") {
            await registerUser(username, password);
        } else {
            await loginUser(username, password);
        }

        closeAuth();
        goProfile();
    } catch (error) {
        showError(error.message, authPassword);
    } finally {
        authSubmit.disabled = false;
    }
});

document.addEventListener("keydown", event => {
    if (!authOverlay.classList.contains("open")) return;

    if (event.key === "Escape") {
        closeAuth();
        return;
    }

    // keep Tab focus inside the dialog
    if (event.key === "Tab") {
        const focusable = [...authOverlay.querySelectorAll(
            "button, input, [href]"
        )].filter(el => el.offsetParent !== null && !el.disabled);

        if (focusable.length === 0) return;

        const first = focusable[0];
        const last = focusable[focusable.length - 1];

        if (event.shiftKey && document.activeElement === first) {
            event.preventDefault();
            last.focus();
        } else if (!event.shiftKey && document.activeElement === last) {
            event.preventDefault();
            first.focus();
        }
    }
});


// ========================================
// 12b. LANDING CONTENT (built from the pattern data)
// ========================================

function renderLanding() {
    // numbers
    const stats = {
        patterns: patterns.length,
        categories: Object.keys(categories).length,
        code: patterns.filter(p => p.code).length,
        life: patterns.filter(p => p.life).length
    };

    document.querySelectorAll("[data-stat]").forEach(el => {
        el.textContent = stats[el.dataset.stat];
    });

    // category cards
    const box = document.getElementById("landingCategories");
    box.innerHTML = "";

    Object.entries(categories).forEach(([key, config]) => {
        const list = patterns.filter(p => p.category === key);

        const card = document.createElement("article");
        card.className = "lc-card";
        card.style.setProperty("--c", config.color);

        card.innerHTML = `
            <div class="lc-tag">
                ${config.label} В· ${String(list.length).padStart(2, "0")}
            </div>
            <h3 class="lc-title">${config.title}</h3>
            <p class="lc-desc">${config.description}</p>
            <div class="lc-list">
                ${list.map(p => `<span>${p.name}</span>`).join("")}
            </div>
        `;

        box.appendChild(card);
    });

    // sample pattern ("look inside")
    const sample = patterns[0];
    const config = categories[sample.category];
    const fileName = sample.name.toLowerCase().replace(/\s+/g, "_") + ".py";

    const preview = document.getElementById("landingPreview");
    preview.style.setProperty("--c", config.color);

    preview.innerHTML = `
        <div class="preview-info">
            <div class="lc-tag" style="--c:${config.color}">
                ${config.label} В· PATTERN #01
            </div>
            <h3>${sample.icon} ${sample.name}</h3>
            <p class="pv-slogan">${sample.slogan}</p>
            <p class="pv-desc">${sample.description}</p>
            <p class="pv-life"><span>// В ЖИЗНИ</span>${sample.life}</p>
        </div>

        <div class="terminal">
            <div class="terminal-bar">
                <i></i><i></i><i></i><span>${fileName}</span>
            </div>
            <pre><code>${highlightCode(sample.code)}</code></pre>
        </div>
    `;
}

function initReveal() {
    if (!("IntersectionObserver" in window)) return;

    document.body.classList.add("reveal-ready");

    const observer = new IntersectionObserver(entries => {
        entries.forEach(entry => {
            if (entry.isIntersecting) {
                entry.target.classList.add("in");
                observer.unobserve(entry.target);
            }
        });
    }, { threshold: 0.12 });

    document.querySelectorAll(".reveal").forEach(el => observer.observe(el));
}


// ========================================
