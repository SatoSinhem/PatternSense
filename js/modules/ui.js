
// 4. SYNTAX HIGHLIGHTING
// ========================================

function highlightCode(code) {
    const escaped = code
        .replace(/&/g, "&amp;")
        .replace(/</g, "&lt;")
        .replace(/>/g, "&gt;");

    return escaped.replace(
        /(#.*|"(?:[^"\\]|\\.)*"|'(?:[^'\\]|\\.)*'|\b(?:class|def|return|if|else|for|in|import|from|None|True|False|pass|as|and|or)\b|\b(?:print|super|type|range|len|iter|deepcopy)\b)/g,

        match => {
            if (match.startsWith("#")) {
                return `<span class="code-comment">${match}</span>`;
            }

            if (
                match.startsWith('"') ||
                match.startsWith("'")
            ) {
                return `<span class="code-string">${match}</span>`;
            }

            if (/^(class|def|return|if|else|for|in|import|from|None|True|False|pass|as|and|or)$/.test(match)) {
                return `<span class="code-keyword">${match}</span>`;
            }

            return `<span class="code-function">${match}</span>`;
        }
    );
}


// ========================================
// 5. CREATE CARD
// ========================================

function createCard(pattern, index) {
    const config = categories[pattern.category];

    const container = document.createElement("article");
    container.className = "card-container";

    container.dataset.category = pattern.category;
    container.dataset.name = pattern.name.toLowerCase();

    container.style.setProperty("--card-color", config.color);
    container.style.setProperty("--card-glow", config.glow);

    const card = document.createElement("div");
    card.className = "card";
    card.tabIndex = 0;
    card.setAttribute("role", "button");
    card.setAttribute("aria-label", pattern.name);
    card.setAttribute("aria-pressed", "false");

    // FRONT SIDE

    const front = document.createElement("div");
    front.className = "card-front";

    front.innerHTML = `
        <div class="card-number">
            PATTERN #${String(index + 1).padStart(2, "0")}
        </div>

        <div>
            <div class="card-icon">${pattern.icon}</div>

            <h3 class="card-name">${pattern.name}</h3>

            <div class="card-category">${config.label}</div>

            <p class="card-slogan">${pattern.slogan}</p>
        </div>

        <div>
            <div class="learned-mark">
                ${learned.has(pattern.name) ? "✓ STUDIED" : ""}
            </div>

            <div class="card-hint">
                [ CLICK TO ACCESS DATA ]
            </div>
        </div>
    `;

    // BACK SIDE

    const back = document.createElement("div");
    back.className = "card-back";

    const usesHTML = pattern.uses
        .map(use => `<li>${use}</li>`)
        .join("");

    back.innerHTML = `
        <div class="back-header">
            <h3>${pattern.name}</h3>
            <span class="close-hint">← BACK</span>
        </div>

        <div class="back-content">
            <h4>// ОПИСАНИЕ</h4>
            <p>${pattern.description}</p>

            <h4>// КОГДА ИСПОЛЬЗОВАТЬ</h4>
            <ul>${usesHTML}</ul>

            <h4>// PYTHON IMPLEMENTATION</h4>
            <pre><code>${highlightCode(pattern.code)}</code></pre>

            <h4>// REAL WORLD EXAMPLE</h4>
            <p class="real-example">${pattern.life}</p>
        </div>
    `;

    card.append(front, back);
    container.appendChild(card);

    // CARD FLIP

    function flipCard() {
        const isFlipped = container.classList.toggle("flipped");

        card.setAttribute(
            "aria-pressed",
            String(isFlipped)
        );

        // Save progress on first flip

        if (!learned.has(pattern.name)) {
            learned.add(pattern.name);

            saveProgress();
            updateProgress();

            front.querySelector(".learned-mark").textContent =
                "✓ STUDIED";
        }
    }

    card.addEventListener("click", flipCard);

    card.addEventListener("keydown", event => {
        if (
            event.key === "Enter" ||
            event.key === " "
        ) {
            event.preventDefault();
            flipCard();
        }
    });

    return container;
}


// ========================================
// 6. RENDER CARDS
// ========================================

const grid = document.getElementById("cardsGrid");

let currentFilter = "all";
let currentSearch = "";

let visibleCards = [];

function renderCards() {
    grid.innerHTML = "";
    visibleCards = [];

    const filtered = patterns
        .map((pattern, index) => ({ pattern, index }))
        .filter(({ pattern }) => {
            const matchesCategory =
                currentFilter === "all" ||
                pattern.category === currentFilter;

            const query = currentSearch.toLowerCase();

            const matchesSearch =
                pattern.name.toLowerCase().includes(query) ||
                pattern.description.toLowerCase().includes(query) ||
                pattern.slogan.toLowerCase().includes(query) ||
                categories[pattern.category].label.toLowerCase().includes(query);

            return matchesCategory && matchesSearch;
        });

    if (filtered.length === 0) {
        grid.innerHTML = `
            <div class="no-results">
                [ ERROR 404 ]
                <br><br>
                ПАТТЕРН НЕ НАЙДЕН
            </div>
        `;
        return;
    }

    filtered.forEach(({ pattern, index }) => {
        const card = createCard(pattern, index);

        grid.appendChild(card);
        visibleCards.push(card);
    });

    observeCards();
}


// ========================================
// 7. SCROLL ANIMATION
// ========================================

let cardObserver;

function observeCards() {
    if (cardObserver) {
        cardObserver.disconnect();
    }

    cardObserver = new IntersectionObserver(entries => {
        entries.forEach(entry => {
            if (entry.isIntersecting) {
                entry.target.classList.add("visible");
                cardObserver.unobserve(entry.target);
            }
        });
    }, {
        threshold: 0.08
    });

    document.querySelectorAll(".card-container").forEach(card => {
        cardObserver.observe(card);
    });
}


// ========================================
// 8. FILTERS
// ========================================

document.querySelectorAll(".filter-btn").forEach(button => {
    button.addEventListener("click", () => {
        document.querySelectorAll(".filter-btn")
            .forEach(btn => btn.classList.remove("active"));

        button.classList.add("active");

        currentFilter = button.dataset.filter;

        renderCards();
    });
});


// ========================================
// 9. SEARCH
// ========================================

document.getElementById("searchInput")
    .addEventListener("input", event => {
        currentSearch = event.target.value.trim();
        renderCards();
    });


// ========================================
// 10. RANDOM PATTERN
// ========================================

function randomPattern() {
    if (visibleCards.length === 0) {
        currentFilter = "all";
        currentSearch = "";

        document.getElementById("searchInput").value = "";

        document.querySelectorAll(".filter-btn")
            .forEach(btn => {
                btn.classList.toggle(
                    "active",
                    btn.dataset.filter === "all"
                );
            });

        renderCards();
    }

    if (visibleCards.length === 0) return;

    const randomIndex = Math.floor(
        Math.random() * visibleCards.length
    );

    const selectedCard = visibleCards[randomIndex];

    selectedCard.scrollIntoView({
        behavior: "smooth",
        block: "center"
    });

    setTimeout(() => {
        if (!selectedCard.classList.contains("flipped")) {
            selectedCard.querySelector(".card").click();
        }
    }, 650);
}


// ========================================
// 11. DIGITAL PARTICLES
// ========================================

const canvas = document.getElementById("particles");
const ctx = canvas.getContext("2d");

let particles = [];

function resizeCanvas() {
    const dpr = Math.min(
        window.devicePixelRatio || 1,
        2
    );

    canvas.width = window.innerWidth * dpr;
    canvas.height = window.innerHeight * dpr;

    canvas.style.width = window.innerWidth + "px";
    canvas.style.height = window.innerHeight + "px";

    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);

    const count = Math.min(
        90,
        Math.floor(window.innerWidth / 15)
    );

    particles = Array.from({ length: count }, () => ({
        x: Math.random() * window.innerWidth,
        y: Math.random() * window.innerHeight,
        speed: Math.random() * 1.5 + 0.3,
        size: Math.random() * 2 + 1,
        opacity: Math.random() * 0.5 + 0.1
    }));
}

function animateParticles() {
    ctx.clearRect(
        0,
        0,
        window.innerWidth,
        window.innerHeight
    );

    particles.forEach(particle => {
        ctx.fillStyle =
            `rgba(5, 217, 232, ${particle.opacity})`;

        ctx.fillRect(
            particle.x,
            particle.y,
            particle.size,
            particle.size * 5
        );

        particle.y += particle.speed;

        if (particle.y > window.innerHeight) {
            particle.y = -10;
            particle.x = Math.random() * window.innerWidth;
        }
    });

    requestAnimationFrame(animateParticles);
}

window.addEventListener("resize", resizeCanvas);


// ========================================
