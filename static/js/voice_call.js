let callActive = false;
let callMuted = false;
let callSeconds = 0;
let callTimer = null;
let recognition = null;

const LANG_LOCALES = {
    "English": "en-US",
    "Hindi": "hi-IN",
    "Polish": "pl-PL",
    "Tamil": "ta-IN",
    "Spanish": "es-ES"
};

function formatCallTime(sec) {
    const m = String(Math.floor(sec / 60)).padStart(2, "0");
    const s = String(sec % 60).padStart(2, "0");
    return `${m}:${s}`;
}

function setCallState(stateText, color = "#34d399") {
    const el = document.getElementById("callStatusText");
    const orb = document.getElementById("callVoiceOrb");
    if (el) { el.innerText = stateText; el.style.color = color; }
    if (orb) {
        orb.style.boxShadow = stateText.includes("Speaking")
            ? "0 0 45px rgba(245, 158, 11, 0.75)"
            : stateText.includes("Listening")
                ? "0 0 40px rgba(52, 211, 153, 0.65)"
                : "0 0 25px rgba(165, 180, 252, 0.45)";
    }
}

function startKundliCall() {
    const SpeechRec = window.SpeechRecognition || window.webkitSpeechRecognition;
    if (!SpeechRec) {
        alert("Voice calling requires Chrome, Edge, or Safari with microphone access.");
        return;
    }
    callActive = true;
    callMuted = false;
    callSeconds = 0;
    document.getElementById("aiCallModal").style.display = "flex";
    document.getElementById("callTimerText").innerText = "00:00";
    document.getElementById("callTranscriptBox").innerText = "Connected to Cosmic Sage. Speak your Kundli question...";
    clearInterval(callTimer);
    callTimer = setInterval(() => {
        callSeconds++;
        document.getElementById("callTimerText").innerText = formatCallTime(callSeconds);
    }, 1000);

    const lang = document.getElementById("inlineAiLang").value || "English";
    const greeting = lang === "Hindi"
        ? "Namaste. Main Cosmic Sage hoon. Apni kundli ke baare mein poochiye."
        : lang === "Polish"
            ? "Witaj. Jestem Cosmic Sage. O co chcesz zapytać w swoim horoskopie?"
            : "Namaste. I am Cosmic Sage, looking at your birth chart. What would you like to ask?";
    speakCallReply(greeting, lang, () => listenNextTurn());
}

function listenNextTurn() {
    if (!callActive || callMuted) return;
    const SpeechRec = window.SpeechRecognition || window.webkitSpeechRecognition;
    if (!SpeechRec) return;

    const lang = document.getElementById("inlineAiLang").value || "English";
    recognition = new SpeechRec();
    recognition.lang = LANG_LOCALES[lang] || "en-US";
    recognition.interimResults = false;
    recognition.maxAlternatives = 1;

    setCallState("Listening to you...", "#34d399");

    recognition.onresult = async (event) => {
        const spoken = event.results[0][0].transcript.trim();
        if (!spoken || !callActive) return;
        document.getElementById("callTranscriptBox").innerHTML = `<strong style="color:#fde68a;">You:</strong> ${spoken}`;
        setCallState("Cosmic Sage is analyzing chart...", "#fbbf24");

        try {
            const res = await fetch("/api/chat", {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({
                    message: spoken + " (Keep your spoken answer natural, warm, and concise in 3-4 sentences without markdown symbols.)",
                    language: lang,
                    chart: typeof ACTIVE_CHART !== "undefined" ? ACTIVE_CHART : null,
                    profile_key: typeof HISTORY_KEY !== "undefined" ? HISTORY_KEY : null
                })
            });
            const data = await res.json();
            if (!callActive) return;
            const replyText = (data.response || data.error || "Please ask again.").replace(/\*\*/g, "").replace(/\*/g, "");
            document.getElementById("callTranscriptBox").innerHTML =
                `<div style="margin-bottom:8px;"><strong style="color:#fde68a;">You:</strong> ${spoken}</div>` +
                `<div><strong style="color:#34d399;">Cosmic Sage:</strong> ${replyText}</div>`;

            if (data.success && typeof HISTORY_KEY !== "undefined" && typeof renderKundliHistory === "function") {
                const items = JSON.parse(localStorage.getItem(HISTORY_KEY) || "[]");
                items.push({ q: spoken, a: data.response, time: new Date().toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" }) });
                localStorage.setItem(HISTORY_KEY, JSON.stringify(items.slice(-25)));
                renderKundliHistory();
            }
            speakCallReply(replyText, lang, () => listenNextTurn());
        } catch (e) {
            setCallState("Connection issue, retrying...", "#f87171");
            setTimeout(() => listenNextTurn(), 1500);
        }
    };

    recognition.onerror = () => {
        if (callActive && !callMuted) setTimeout(() => listenNextTurn(), 900);
    };
    recognition.onend = () => {
        if (callActive && !callMuted && !window.speechSynthesis.speaking) {
            setTimeout(() => listenNextTurn(), 600);
        }
    };
    try { recognition.start(); } catch (e) {}
}

function speakCallReply(text, lang, onDone) {
    if (!callActive) return;
    window.speechSynthesis.cancel();
    setCallState("Cosmic Sage is speaking...", "#fde68a");
    const utter = new SpeechSynthesisUtterance(text);
    utter.lang = LANG_LOCALES[lang] || "en-US";
    utter.rate = 1.0;
    utter.onend = () => { if (callActive && onDone) onDone(); };
    utter.onerror = () => { if (callActive && onDone) onDone(); };
    window.speechSynthesis.speak(utter);
}

function toggleCallMute() {
    callMuted = !callMuted;
    const btn = document.getElementById("callMuteBtn");
    if (callMuted) {
        if (recognition) try { recognition.stop(); } catch (e) {}
        setCallState("Microphone Muted", "#fda4af");
        btn.innerHTML = '<i class="fas fa-microphone-slash"></i> Unmute';
    } else {
        btn.innerHTML = '<i class="fas fa-microphone"></i> Mute';
        listenNextTurn();
    }
}

function interruptAiSpeech() {
    window.speechSynthesis.cancel();
    if (callActive && !callMuted) listenNextTurn();
}

function endKundliCall() {
    callActive = false;
    clearInterval(callTimer);
    window.speechSynthesis.cancel();
    if (recognition) try { recognition.stop(); } catch (e) {}
    document.getElementById("aiCallModal").style.display = "none";
}
