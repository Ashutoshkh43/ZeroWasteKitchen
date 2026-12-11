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

document.addEventListener("DOMContentLoaded", () => {
    const chatForm = document.getElementById("chat-form");
    const chatInput = document.getElementById("chat-input");
    const chatMessages = document.getElementById("chat-messages");
    const chatBtn = document.getElementById("chat-send-btn");
    if (!chatForm || !chatInput || !chatMessages || !chatBtn) return;

    const appendMsg = (text, cls) => {
        const div = document.createElement("div");
        div.className = `chat-msg ${cls}`;
        div.textContent = text;
        chatMessages.appendChild(div);
        chatMessages.scrollTop = chatMessages.scrollHeight;
    };

    chatForm.addEventListener("submit", async (e) => {
        e.preventDefault();
        const msg = chatInput.value.trim();
        if (!msg) return;
        appendMsg(msg, "chat-user");
        chatInput.value = "";
        chatBtn.disabled = true;

        try {
            const res = await fetch("/api/ai-chat", {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({ message: msg }),
            });
            const data = await res.json();
            appendMsg(data.reply || "No response.", "chat-bot");
        } catch {
            appendMsg("Could not reach AI assistant right now.", "chat-bot");
        } finally {
            chatBtn.disabled = false;
        }
    });
});
