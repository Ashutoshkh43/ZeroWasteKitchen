document.addEventListener("DOMContentLoaded", () => {
    const toggle = document.querySelector(".nav-toggle");
    const nav = document.getElementById("site-nav");
    if (!toggle || !nav) return;

    toggle.addEventListener("click", () => {
        const isOpen = nav.classList.toggle("open");
        toggle.setAttribute("aria-expanded", String(isOpen));
    });
});

document.addEventListener("DOMContentLoaded", () => {
    const aiBtn = document.getElementById("ai-suggest-btn");
    const aiOut = document.getElementById("ai-suggest-output");
    if (!aiBtn || !aiOut) return;

    aiBtn.addEventListener("click", async () => {
        aiBtn.disabled = true;
        aiOut.textContent = "Thinking of Indian zero-waste ideas...";
        try {
            const res = await fetch("/api/ai-suggestions", { method: "POST" });
            const data = await res.json();
            aiOut.textContent = data.suggestion || "No suggestion available.";
        } catch {
            aiOut.textContent = "Could not fetch AI suggestion right now.";
        } finally {
            aiBtn.disabled = false;
        }
    });
});
