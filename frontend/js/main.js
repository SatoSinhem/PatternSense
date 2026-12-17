// ========================================
// ENTRY POINT: hash router and global UI
// ========================================

import { currentUser, initAuth, openAuth, renderProfile } from "./auth.js";
import { startParticles } from "./particles.js";
import { initArchitecture } from "./views/architecture.js";
import { initCases } from "./views/cases.js";
import { initCatalog, openPattern, randomPattern } from "./views/catalog.js";
import { initCompare } from "./views/compare.js";
import { initDashboard } from "./views/dashboard.js";
import { initQuiz } from "./views/quiz.js";
import { initRefactoring } from "./views/refactoring.js";

const TITLES = {
    home: "PatternSense // Design Patterns",
    catalog: "PatternSense // Design Patterns Database",
    quiz: "Тесты // PatternSense",
    dashboard: "Dashboard // PatternSense",
    architecture: "Architecture // PatternSense",
    compare: "Сравнение паттернов // PatternSense",
    refactoring: "Refactoring Lab // PatternSense",
    cases: "Практические кейсы // PatternSense"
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
    // Plain anchors like "#about" scroll inside the home page.
    if (location.hash && !location.hash.startsWith("#/")) {
        showView("home");
        return;
    }

    const { view, param } = parseHash();
    const previous = document.querySelector(".view:not([hidden])")?.dataset.view;

    // профиль и библиотека доступны только после входа
    if ((view === "catalog" || view === "pattern") && !currentUser()) {
        history.replaceState(null, "", location.pathname);
        showView("home");
        openAuth("login");
        return;
    }
    if (view === "catalog" || view === "pattern") renderProfile();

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
        case "compare":
            showView("compare");
            initCompare(param);
            break;
        case "refactoring":
            showView("refactoring");
            initRefactoring(param);
            break;
        case "cases":
            showView("cases");
            initCases(param);
            break;
        case "pattern":
            showView("catalog");
            await initCatalog();
            openPattern(param);
            return;
        case "catalog":
            showView("catalog");
            await initCatalog();
            break;
        default:
            showView("home");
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
        if (parseHash().view !== "catalog") location.hash = "#/catalog";
        setTimeout(randomPattern, 50);
    }
});

// Header shadow after scrolling.
window.addEventListener("scroll", () => {
    document.body.classList.toggle("scrolled", window.scrollY > 10);
}, { passive: true });


// ------------------------------------------------------------------ start

startParticles(document.getElementById("particles"));
// The session must be known before the first route: the profile is private.
await initAuth();
window.addEventListener("hashchange", route);
route();
