// ========================================
// ENTRY POINT: hash router and global UI
// ========================================

import { api } from "./api.js";
import { startParticles } from "./particles.js";
import { initArchitecture } from "./views/architecture.js";
import { initCatalog, openPattern, randomPattern } from "./views/catalog.js";
import { initDashboard } from "./views/dashboard.js";
import { initQuiz } from "./views/quiz.js";

const TITLES = {
    catalog: "PatternSense // Design Patterns Database",
    quiz: "Тесты // PatternSense",
    dashboard: "Dashboard // PatternSense",
    architecture: "Architecture // PatternSense"
};

// "#/quiz/singleton" -> { view: "quiz", param: "singleton" }
function parseHash() {
    const [, view = "", param = ""] = location.hash.match(/^#\/([^/]*)\/?(.*)$/) || [];
    return { view, param: decodeURIComponent(param) };
}

function showView(name) {
    document.querySelectorAll(".view").forEach(section => {
        section.hidden = section.dataset.view !== name;
    });
    document.querySelectorAll(".main-nav a").forEach(link => {
        const active = link.dataset.route === name;
        link.classList.toggle("active", active);
        if (active) link.setAttribute("aria-current", "page");
        else link.removeAttribute("aria-current");
    });
    document.title = TITLES[name];
    closeMenu();
}

async function route() {
    // Plain anchors like "#database" scroll inside the catalog page.
    if (location.hash && !location.hash.startsWith("#/")) {
        showView("catalog");
        await initCatalog();
        return;
    }

    const { view, param } = parseHash();
    const previous = document.querySelector(".view:not([hidden])")?.dataset.view;

    switch (view) {
        case "quiz":
            showView("quiz");
            initQuiz(param);
            break;
        case "dashboard":
            showView("dashboard");
            initDashboard();
            break;
        case "architecture":
            showView("architecture");
            initArchitecture();
            break;
        case "pattern":
            showView("catalog");
            await initCatalog();
            openPattern(param);
            return;
        default:
            showView("catalog");
            await initCatalog();
    }

    if (previous && previous !== view) {
        window.scrollTo({ top: 0, behavior: "instant" });
        document.getElementById("app").focus({ preventScroll: true });
    }
}

// ------------------------------------------------------------ mobile menu

const toggle = document.getElementById("navToggle");

function closeMenu() {
    document.body.classList.remove("nav-open");
    toggle.setAttribute("aria-expanded", "false");
}

toggle.addEventListener("click", () => {
    const open = document.body.classList.toggle("nav-open");
    toggle.setAttribute("aria-expanded", String(open));
});

document.addEventListener("keydown", event => {
    if (event.key === "Escape") closeMenu();
});

// ---------------------------------------------------------- global actions

document.addEventListener("click", event => {
    if (event.target.closest('[data-action="random"]')) {
        if (parseHash().view !== "" && location.hash.startsWith("#/")) location.hash = "#/";
        setTimeout(randomPattern, 50);
    }
});

// Header shadow after scrolling.
window.addEventListener("scroll", () => {
    document.body.classList.toggle("scrolled", window.scrollY > 10);
}, { passive: true });

// ------------------------------------------------------------- API status

async function checkApi() {
    const status = document.getElementById("apiStatus");
    try {
        const health = await api.health();
        status.className = "header-status online";
        status.querySelector(".status-text").textContent = `SYSTEM ONLINE · v${health.version}`;
    } catch {
        status.className = "header-status offline";
        status.querySelector(".status-text").textContent = "API OFFLINE";
    }
}

// ------------------------------------------------------------------ start

startParticles(document.getElementById("particles"));
checkApi();
setInterval(checkApi, 30000);
window.addEventListener("hashchange", route);
route();
