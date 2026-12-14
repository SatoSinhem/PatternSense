
// ========================================
// 1. PATTERN DATABASE
// ========================================

const patterns = [

{
    name: "Singleton",
    category: "creational",
    icon: "👑",
    slogan: "Один экземпляр — один доступ.",
    description: "Singleton гарантирует, что у класса существует только один экземпляр, и предоставляет глобальную точку доступа к нему. Решает проблему создания нескольких объектов, когда система должна использовать общий ресурс.",
    uses: [
        "Когда нужен единый объект конфигурации приложения.",
        "Когда несколько компонентов должны обращаться к одному общему менеджеру.",
        "Когда необходимо контролировать создание экземпляра."
    ],
    code: `class Singleton:
    _instance = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

a = Singleton()
b = Singleton()

print(a is b)  # True`,
    life: "Как единственный президент государства: должность занимает один человек одновременно."
},

{
    name: "Factory Method",
    category: "creational",
    icon: "🏭",
    slogan: "Создание объектов без привязки к классам.",
    description: "Factory Method определяет общий интерфейс создания объектов, позволяя подклассам выбирать конкретный тип создаваемого объекта. Это уменьшает зависимость основного кода от конкретных классов.",
    uses: [
        "Когда заранее неизвестно, какой объект понадобится.",
        "Когда создание объектов должно расширяться через новые классы.",
        "Когда нужно отделить создание объектов от их использования."
    ],
    code: `class Transport:
    def deliver(self):
        pass

class Truck(Transport):
    def deliver(self):
        return "Доставка грузовиком"

class Factory:
    def create(self):
        return Truck()

transport = Factory().create()
print(transport.deliver())`,
    life: "Фабрика автомобилей: клиент заказывает транспорт, а фабрика решает, какой автомобиль создать."
},

{
    name: "Abstract Factory",
    category: "creational",
    icon: "🏗️",
    slogan: "Семейства объектов работают вместе.",
    description: "Abstract Factory предоставляет интерфейс для создания семейств связанных объектов, не указывая их конкретные классы. Позволяет менять целое семейство компонентов без изменения клиентского кода.",
    uses: [
        "Когда приложение поддерживает несколько визуальных тем.",
        "Когда объекты должны быть совместимы друг с другом.",
        "Когда нужно создавать семейства компонентов для разных платформ."
    ],
    code: `class DarkFactory:
    def button(self):
        return "Dark Button"

    def window(self):
        return "Dark Window"

class LightFactory:
    def button(self):
        return "Light Button"

    def window(self):
        return "Light Window"

ui = DarkFactory()
print(ui.button())
print(ui.window())`,
    life: "Комплект мебели: стол и стулья покупаются в одном стиле и гармонично сочетаются."
},

{
    name: "Builder",
    category: "creational",
    icon: "🧱",
    slogan: "Сложный объект собирается поэтапно.",
    description: "Builder отделяет процесс построения сложного объекта от его представления. Позволяет создавать разные варианты объекта, используя одинаковую последовательность этапов.",
    uses: [
        "Когда объект имеет много параметров.",
        "Когда создание объекта состоит из нескольких этапов.",
        "Когда нужно создавать разные конфигурации одного объекта."
    ],
    code: `class Computer:
    def __init__(self):
        self.parts = []

    def add(self, part):
        self.parts.append(part)

builder = Computer()
builder.add("CPU")
builder.add("RAM")
builder.add("GPU")

print(builder.parts)`,
    life: "Сборка компьютера: сначала устанавливают процессор, затем память и видеокарту."
},

{
    name: "Prototype",
    category: "creational",
    icon: "🧬",
    slogan: "Создавай копии уже существующих объектов.",
    description: "Prototype позволяет создавать новые объекты путём копирования существующих экземпляров. Это удобно, когда создание объекта с нуля дорого или требует сложной настройки.",
    uses: [
        "Когда объекты имеют сложную конфигурацию.",
        "Когда требуется быстро создавать похожие объекты.",
        "Когда создание объекта с нуля требует много ресурсов."
    ],
    code: `import copy

class Enemy:
    def __init__(self, name, hp):
        self.name = name
        self.hp = hp

original = Enemy("Robot", 100)
clone = copy.deepcopy(original)

clone.name = "Robot Clone"

print(original.name)
print(clone.name)`,
    life: "Клонирование персонажа в игре с сохранением его характеристик."
},

{
    name: "Adapter",
    category: "structural",
    icon: "🔌",
    slogan: "Несовместимое становится совместимым.",
    description: "Adapter преобразует интерфейс одного класса в интерфейс, ожидаемый другим классом. Позволяет использовать несовместимые компоненты без изменения их исходного кода.",
    uses: [
        "Когда интегрируются системы с разными интерфейсами.",
        "Когда нужно использовать старый код с новым приложением.",
        "Когда сторонняя библиотека имеет неподходящий интерфейс."
    ],
    code: `class OldSystem:
    def old_request(self):
        return "Old format"

class Adapter:
    def __init__(self, old):
        self.old = old

    def request(self):
        return self.old.old_request()

system = Adapter(OldSystem())
print(system.request())`,
    life: "Переходник для розетки позволяет подключить устройство с другой вилкой."
},

{
    name: "Decorator",
    category: "structural",
    icon: "🎨",
    slogan: "Добавляй возможности без изменения класса.",
    description: "Decorator динамически добавляет объекту новые обязанности, оборачивая его в дополнительный объект. Позволяет расширять функциональность без создания множества подклассов.",
    uses: [
        "Когда нужно добавить функциональность существующему объекту.",
        "Когда дополнительные возможности должны подключаться динамически.",
        "Когда наследование становится слишком сложным."
    ],
    code: `class Coffee:
    def cost(self):
        return 100

class MilkDecorator:
    def __init__(self, coffee):
        self.coffee = coffee

    def cost(self):
        return self.coffee.cost() + 30

coffee = MilkDecorator(Coffee())
print(coffee.cost())`,
    life: "Обычный кофе: добавление молока или сиропа меняет напиток, но не сам рецепт основы."
},

{
    name: "Facade",
    category: "structural",
    icon: "🏛️",
    slogan: "Сложная система — простой интерфейс.",
    description: "Facade предоставляет упрощённый интерфейс для взаимодействия со сложной подсистемой. Скрывает внутреннюю сложность и позволяет клиенту выполнять операции через одну точку входа.",
    uses: [
        "Когда подсистема состоит из множества компонентов.",
        "Когда необходимо упростить взаимодействие с библиотекой.",
        "Когда нужно уменьшить количество зависимостей между компонентами."
    ],
    code: `class CPU:
    def start(self):
        print("CPU started")

class Disk:
    def load(self):
        print("Disk loaded")

class Computer:
    def __init__(self):
        self.cpu = CPU()
        self.disk = Disk()

    def start(self):
        self.cpu.start()
        self.disk.load()

Computer().start()`,
    life: "Пульт телевизора: одна кнопка включает сложную последовательность внутренних процессов."
},

{
    name: "Proxy",
    category: "structural",
    icon: "🛡️",
    slogan: "Контролируй доступ к объекту.",
    description: "Proxy предоставляет объект-заместитель, который управляет доступом к другому объекту. Он может проверять права доступа, откладывать создание объекта или кэшировать результаты.",
    uses: [
        "Когда необходим контроль доступа к объекту.",
        "Когда объект создаётся только при необходимости.",
        "Когда требуется кэширование результатов."
    ],
    code: `class Database:
    def query(self):
        return "Database response"

class Proxy:
    def __init__(self):
        self.db = Database()

    def query(self, user):
        if user == "admin":
            return self.db.query()
        return "Access denied"

proxy = Proxy()
print(proxy.query("admin"))`,
    life: "Охранник в здании: проверяет посетителей перед тем, как разрешить доступ."
},

{
    name: "Composite",
    category: "structural",
    icon: "🌳",
    slogan: "Одинаковая работа с объектами и группами.",
    description: "Composite организует объекты в древовидную структуру и позволяет работать с отдельными объектами и группами одинаковым способом. Особенно полезен для представления иерархических данных.",
    uses: [
        "Когда данные имеют древовидную структуру.",
        "Когда нужно одинаково обрабатывать элементы и группы.",
        "Когда создаются меню, файловые системы или UI-компоненты."
    ],
    code: `class Component:
    def show(self):
        pass

class File(Component):
    def __init__(self, name):
        self.name = name

    def show(self):
        print(self.name)

class Folder(Component):
    def __init__(self):
        self.items = []

    def add(self, item):
        self.items.append(item)

    def show(self):
        for item in self.items:
            item.show()

folder = Folder()
folder.add(File("data.txt"))
folder.show()`,
    life: "Папки компьютера: папка содержит другие папки и отдельные файлы."
},

{
    name: "Observer",
    category: "behavioral",
    icon: "👁️",
    slogan: "Один объект уведомляет многих.",
    description: "Observer определяет зависимость между объектами, при которой изменение состояния одного объекта автоматически уведомляет подписчиков. Позволяет реализовать систему событий и подписок.",
    uses: [
        "Когда несколько объектов следят за изменениями одного объекта.",
        "Когда создаётся система уведомлений.",
        "Когда нужно реализовать подписки и события."
    ],
    code: `class Subject:
    def __init__(self):
        self.observers = []

    def subscribe(self, observer):
        self.observers.append(observer)

    def notify(self, message):
        for observer in self.observers:
            observer.update(message)

class User:
    def update(self, message):
        print(message)

subject = Subject()
subject.subscribe(User())
subject.notify("New update!")`,
    life: "Подписка на YouTube: автор публикует видео, а подписчики получают уведомление."
},

{
    name: "Strategy",
    category: "behavioral",
    icon: "♟️",
    slogan: "Выбирай алгоритм во время выполнения.",
    description: "Strategy определяет семейство взаимозаменяемых алгоритмов и позволяет выбирать нужный алгоритм независимо от клиента. Помогает избежать большого количества условных операторов.",
    uses: [
        "Когда есть несколько способов решения одной задачи.",
        "Когда алгоритм должен меняться во время выполнения.",
        "Когда нужно заменить сложные конструкции if/else."
    ],
    code: `class Walk:
    def move(self):
        return "Walking"

class Fly:
    def move(self):
        return "Flying"

class Character:
    def __init__(self, strategy):
        self.strategy = strategy

    def move(self):
        return self.strategy.move()

hero = Character(Fly())
print(hero.move())`,
    life: "Навигатор: выбирает маршрут на автомобиле, пешком или на общественном транспорте."
},

{
    name: "Command",
    category: "behavioral",
    icon: "🎮",
    slogan: "Преврати действие в отдельный объект.",
    description: "Command превращает запрос в самостоятельный объект, содержащий всю необходимую информацию для выполнения действия. Это позволяет откладывать выполнение, ставить команды в очередь и реализовывать отмену.",
    uses: [
        "Когда нужно реализовать отмену действий.",
        "Когда операции должны храниться в очереди.",
        "Когда отправитель не должен знать детали выполнения команды."
    ],
    code: `class Light:
    def on(self):
        print("Light ON")

class TurnOnCommand:
    def __init__(self, light):
        self.light = light

    def execute(self):
        self.light.on()

class Remote:
    def press(self, command):
        command.execute()

light = Light()
command = TurnOnCommand(light)
Remote().press(command)`,
    life: "Кнопка пульта: нажатие запускает заранее определённую команду телевизора."
},

{
    name: "State",
    category: "behavioral",
    icon: "🔄",
    slogan: "Поведение зависит от текущего состояния.",
    description: "State позволяет объекту изменять своё поведение в зависимости от внутреннего состояния. Вместо множества условных операторов каждое состояние представляется отдельным классом.",
    uses: [
        "Когда поведение объекта зависит от его состояния.",
        "Когда переходов между состояниями становится много.",
        "Когда нужно упростить сложные условия."
    ],
    code: `class OnState:
    def press(self):
        return OffState()

class OffState:
    def press(self):
        return OnState()

class Switch:
    def __init__(self):
        self.state = OffState()

    def press(self):
        self.state = self.state.press()

switch = Switch()
switch.press()
print(type(switch.state).__name__)`,
    life: "Светофор: поведение меняется в зависимости от текущего цвета."
},

{
    name: "Iterator",
    category: "behavioral",
    icon: "📚",
    slogan: "Перебирай элементы без знания структуры.",
    description: "Iterator предоставляет последовательный доступ к элементам коллекции, не раскрывая её внутреннюю структуру. Позволяет обходить различные коллекции единообразным способом.",
    uses: [
        "Когда нужно последовательно перебирать коллекцию.",
        "Когда внутренняя структура коллекции должна оставаться скрытой.",
        "Когда нужно поддерживать разные способы обхода данных."
    ],
    code: `class MyCollection:
    def __init__(self, items):
        self.items = items

    def __iter__(self):
        return iter(self.items)

collection = MyCollection(
    ["Python", "Java", "C++"]
)

for item in collection:
    print(item)`,
    life: "Книга: читаешь страницы по порядку, не задумываясь о механизме хранения страниц."
}

];


// ========================================
// 2. CATEGORY CONFIGURATION
// ========================================

const categories = {
    creational: {
        label: "CREATIONAL",
        color: "#05d9e8",
        glow: "#05d9e855"
    },

    structural: {
        label: "STRUCTURAL",
        color: "#ff2a6d",
        glow: "#ff2a6d55"
    },

    behavioral: {
        label: "BEHAVIORAL",
        color: "#b026ff",
        glow: "#b026ff55"
    }
};


// ========================================
// 3. LEARNING PROGRESS
// ========================================

const STORAGE_KEY = "cyberPatternsLearned";

let learned = new Set();

try {
    const saved = JSON.parse(
        localStorage.getItem(STORAGE_KEY) || "[]"
    );

    if (Array.isArray(saved)) {
        learned = new Set(
            saved.filter(name =>
                patterns.some(pattern => pattern.name === name)
            )
        );
    }
} catch (error) {
    console.warn("Progress could not be loaded:", error);
}

function saveProgress() {
    try {
        localStorage.setItem(
            STORAGE_KEY,
            JSON.stringify([...learned])
        );
    } catch (error) {
        console.warn("Progress could not be saved:", error);
    }
}

function updateProgress() {
    const count = learned.size;
    const percent = (count / patterns.length) * 100;

    document.getElementById("learnedCount").textContent = count;

    document.getElementById("progressFill").style.width =
        percent + "%";
}


// ========================================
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
            <span class="close-hint">↻ BACK</span>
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
// 12. INITIALIZATION
// ========================================

resizeCanvas();
animateParticles();

updateProgress();
renderCards();
