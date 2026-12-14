// ========================================
// DIGITAL RAIN BACKGROUND
// ========================================

export function startParticles(canvas) {
    const ctx = canvas.getContext("2d");
    const reducedMotion = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    let particles = [];

    function resize() {
        const dpr = Math.min(window.devicePixelRatio || 1, 2);
        canvas.width = window.innerWidth * dpr;
        canvas.height = window.innerHeight * dpr;
        canvas.style.width = `${window.innerWidth}px`;
        canvas.style.height = `${window.innerHeight}px`;
        ctx.setTransform(dpr, 0, 0, dpr, 0, 0);

        const count = Math.min(90, Math.floor(window.innerWidth / 15));
        particles = Array.from({ length: count }, () => ({
            x: Math.random() * window.innerWidth,
            y: Math.random() * window.innerHeight,
            speed: Math.random() * 1.5 + 0.3,
            size: Math.random() * 2 + 1,
            opacity: Math.random() * 0.5 + 0.1
        }));
    }

    function draw() {
        ctx.clearRect(0, 0, window.innerWidth, window.innerHeight);
        for (const particle of particles) {
            ctx.fillStyle = `rgba(5, 217, 232, ${particle.opacity})`;
            ctx.fillRect(particle.x, particle.y, particle.size, particle.size * 5);
            particle.y += particle.speed;
            if (particle.y > window.innerHeight) {
                particle.y = -10;
                particle.x = Math.random() * window.innerWidth;
            }
        }
    }

    function loop() {
        // Do not waste CPU while the tab is hidden.
        if (!document.hidden) draw();
        requestAnimationFrame(loop);
    }

    window.addEventListener("resize", resize);
    resize();
    if (reducedMotion) draw();
    else loop();
}
