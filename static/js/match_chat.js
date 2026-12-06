function escMatchHtml(s) {
    return s
        .replace(/&/g, "&amp;")
        .replace(/</g, "&lt;")
        .replace(/>/g, "&gt;")
        .replace(/\*\*(.+?)\*\*/g, '<strong style="color:#fde68a;">$1</strong>')
        .replace(/\*(.+?)\*/g, '<em style="color:#e9d5ff;">$1</em>')
        .replace(/\n/g, "<br>");
}

function askMatchPrompt(q) {
    const inp = document.getElementById("matchAiInput");
    if (inp) {
        inp.value = q;
        sendMatchAi();
    }
}

async function sendMatchAi() {
    const inp = document.getElementById("matchAiInput");
    const btn = document.getElementById("matchAiBtn");
    const box = document.getElementById("matchAiReply");
    const lang = document.getElementById("matchAiLang").value;
    const summary = document.getElementById("matchSummaryData").value;
    const q = inp.value.trim();
    if (!q) return;

    inp.value = "";
    btn.disabled = true;
    btn.innerText = "Consulting...";
    box.style.display = "block";
    box.innerHTML += `<div id="pendingMatchMsg" style="color:#fbbf24;padding:6px 0;">Analyzing couple synastry for: "${escMatchHtml(q)}"...</div>`;
    box.scrollTop = box.scrollHeight;

    try {
        const res = await fetch("/api/match-chat", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ question: q, language: lang, summary: summary })
        });
        const data = await res.json();
        const pending = document.getElementById("pendingMatchMsg");
        if (pending) pending.remove();
        if (data.success) {
            box.innerHTML += `
                <div style="margin-bottom:14px;padding-bottom:14px;border-bottom:1px solid rgba(245,208,138,0.16);">
                    <div style="color:#fde68a;font-weight:600;font-size:0.88rem;margin-bottom:6px;">Q: ${escMatchHtml(q)}</div>
                    <div style="color:#f8fafc;line-height:1.62;">${escMatchHtml(data.response)}</div>
                </div>`;
        } else {
            box.innerHTML += `<div style="color:#f87171;">${escMatchHtml(data.error || "Unable to respond.")}</div>`;
        }
    } catch (e) {
        const pending = document.getElementById("pendingMatchMsg");
        if (pending) pending.remove();
        box.innerHTML += '<div style="color:#f87171;">Connection error. Please try again.</div>';
    } finally {
        btn.disabled = false;
        btn.innerText = "Ask AI";
        box.scrollTop = box.scrollHeight;
    }
}
