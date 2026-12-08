
// 3. LEARNING PROGRESS
// ========================================

const GUEST_KEY   = "cyberPatternsLearned";   // progress of a guest (as before)
const USERS_KEY   = "cyberPatternsUsers";     // registered accounts
const SESSION_KEY = "cyberPatternsSession";   // who is logged in

let learned = new Set();
let currentUser = null;   // display name of the logged-in user, or null (guest)

function readJSON(key, fallback) {
    try {
        const value = JSON.parse(localStorage.getItem(key));
        return value === null || value === undefined ? fallback : value;
    } catch (error) {
        return fallback;
    }
}

function writeJSON(key, value) {
    try {
        localStorage.setItem(key, JSON.stringify(value));
        return true;
    } catch (error) {
        console.warn("Storage write failed:", error);
        return false;
    }
}

function getUsers() {
    const users = readJSON(USERS_KEY, {});
    return users && typeof users === "object" && !Array.isArray(users)
        ? users
        : {};
}

// every account has its own progress key
function progressKeyFor(user) {
    return user
        ? `${GUEST_KEY}:user:${user.toLowerCase()}`
        : GUEST_KEY;
}

function loadProgress() {
    const saved = readJSON(progressKeyFor(currentUser), []);

    learned = new Set(
        Array.isArray(saved)
            ? saved.filter(name =>
                patterns.some(pattern => pattern.name === name)
            )
            : []
    );
}

function saveProgress() {
    writeJSON(progressKeyFor(currentUser), [...learned]);
}

// restore the previous session
(function restoreSession() {
    const name = readJSON(SESSION_KEY, null);
    const account = typeof name === "string"
        ? getUsers()[name.toLowerCase()]
        : null;

    if (account) currentUser = account.name;
})();

loadProgress();

function updateProgress() {
    const count = learned.size;
    const percent = (count / patterns.length) * 100;

    document.getElementById("learnedCount").textContent = count;

    document.getElementById("progressFill").style.width =
        percent + "%";

    if (currentUser) renderProfileDash();
}


// ========================================
