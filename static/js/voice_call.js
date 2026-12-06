let callActive = false;
let callMuted = false;
let callSeconds = 0;
let callTimer = null;
let recognition = null;
let isListening = false;
let cachedVoices = [];

const LANG_LOCALES = { "English": "en-US", "Hindi": "hi-IN", "Polish": "pl-PL", "Tamil": "ta-IN", "Spanish": "es-ES" };

function loadAvailableVoices() {
    if ("speechSynthesis" in window) cachedVoices = window.speechSynthesis.getVoices() || [];
}
if ("speechSynthesis" in window) {
    loadAvailableVoices();
    window.speechSynthesis.onvoiceschanged = loadAvailableVoices;
}

function pickBestGirlVoice(locale) {
    if (!cachedVoices.length) loadAvailableVoices();
    const prefix = locale.split("-")[0].toLowerCase();
    const matching = cachedVoices.filter(v => v.lang && v.lang.toLowerCase().startsWith(prefix));
    const pool = matching.length ? matching : cachedVoices;
    const preferred = ["ava", "aria", "jenny", "emma", "sonia", "libby", "google uk english female", "google us english", "samantha", "karen", "zira", "lekha", "swara", "zosia", "paulina", "monica", "female", "natural"];
    for (const kw of preferred) {
        const found = pool.find(v => v.name.toLowerCase().includes(kw) && !v.name.toLowerCase().includes("male"));
        if (found) return found;
    }
    return pool.find(v => !/david|mark|george|daniel|rishi|male/i.test(v.name)) || pool[0] || null;
}

function setCallState(text, color) {
    const el = document.getElementById("callStatusText");
    if (el) { el.innerText = text; el.style.color = color || "#34d399"; }
}

function startKundliCall() {
    const modal = document.getElementById("aiCallModal");
    if (modal) modal.style.display = "flex";
    const SpeechRec = window.SpeechRecognition || window.webkitSpeechRecognition;
    if (!SpeechRec) {
        setCallState("Voice recognition not supported in this browser (use Chrome or Edge)", "#f87171");
        return;
    }
    loadAvailableVoices();
    if ("speechSynthesis" in window) window.speechSynthesis.cancel();
    callActive = true;
    callMuted = false;
    callSeconds = 0;
    isListening = false;
    document.getElementById("callTimerText").innerText = "00:00";
    document.getElementById("callTranscriptBox").innerHTML = '<span style="color:#fde68a;">Namaste!</span> Speak your Kundli question now...';
    clearInterval(callTimer);
    callTimer = setInterval(() => {
        callSeconds++;
        const m = String(Math.floor(callSeconds / 60)).padStart(2, "0");
        const s = String(callSeconds % 60).padStart(2, "0");
        document.getElementById("callTimerText").innerText = m + ":" + s;
    }, 1000);
    listenNextTurn();
}

function listenNextTurn() {
    if (!callActive || callMuted || isListening) return;
    const SpeechRec = window.SpeechRecognition || window.webkitSpeechRecognition;
    if (!SpeechRec) return;
    if (recognition) { try { recognition.abort(); } catch (e) {} }
    const langEl = document.getElementById("inlineAiLang");
    const lang = langEl ? langEl.value : "English";
    recognition = new SpeechRec();
    recognition.lang = LANG_LOCALES[lang] || "en-US";
    recognition.interimResults = true;
    recognition.continuous = false;
    let finalSpoken = "";
    isListening = true;
    setCallState("Listening to you... Speak now", "#34d399");

    recognition.onresult = (event) => {
        let interim = "";
        for (let i = event.resultIndex; i < event.results.length; i++) {
            const txt = event.results[i][0].transcript;
            if (event.results[i].isFinal) finalSpoken += txt; else interim += txt;
        }
        const live = (finalSpoken || interim).trim();
        if (live) document.getElementById("callTranscriptBox").innerHTML = '<strong style="color:#fde68a;">You:</strong> ' + live;
    };

    recognition.onerror = (ev) => {
        isListening = false;
        if (!callActive || callMuted) return;
        if (ev.error === "not-allowed") { setCallState("Microphone blocked - allow mic in browser bar", "#f87171"); return; }
        setTimeout(listenNextTurn, 700);
    };

    recognition.onend = async () => {
        isListening = false;
        if (!callActive || callMuted) return;
        const spoken = finalSpoken.trim();
        if (!spoken) { setTimeout(listenNextTurn, 400); return; }
        setCallState("Cosmic Sage is analyzing chart...", "#fbbf24");
        try {
            const res = await fetch("/api/chat", {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({
                    message: spoken + " (Keep your spoken answer warm, natural, and concise in 3-4 sentences without markdown symbols.)",
                    language: lang,
                    chart: typeof ACTIVE_CHART !== "undefined" ? ACTIVE_CHART : null,
                    profile_key: typeof HISTORY_KEY !== "undefined" ? HISTORY_KEY : null
                })
            });
            const data = await res.json();
            if (!callActive) return;
            const reply = (data.response || data.error || "Please ask again.").replace(/\*\*/g, "").replace(/\*/g, "");
            document.getElementById("callTranscriptBox").innerHTML =
                '<div style="margin-bottom:8px;"><strong style="color:#fde68a;">You:</strong> ' + spoken + '</div>' +
                '<div><strong style="color:#34d399;">Cosmic Sage:</strong> ' + reply + '</div>';
            if (data.success && typeof HISTORY_KEY !== "undefined" && typeof renderKundliHistory === "function") {
                const items = JSON.parse(localStorage.getItem(HISTORY_KEY) || "[]");
                items.push({ q: spoken, a: data.response, time: new Date().toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" }) });
                localStorage.setItem(HISTORY_KEY, JSON.stringify(items.slice(-25)));
                renderKundliHistory();
            }
            speakCallReply(reply, lang, listenNextTurn);
        } catch (e) {
            setCallState("Connection issue, retrying...", "#f87171");
            setTimeout(listenNextTurn, 1500);
        }
    };
    try { recognition.start(); } catch (e) { isListening = false; setTimeout(listenNextTurn, 800); }
}

function speakCallReply(text, lang, onDone) {
    if (!callActive || !("speechSynthesis" in window)) return;
    window.speechSynthesis.cancel();
    setCallState("Cosmic Sage is speaking...", "#fde68a");
    const locale = LANG_LOCALES[lang] || "en-US";
    const utter = new SpeechSynthesisUtterance(text);
    utter.lang = locale;
    const v = pickBestGirlVoice(locale);
    if (v) utter.voice = v;
    utter.pitch = 1.04;
    utter.rate = 0.97;
    let done = false;
    const finish = () => { if (!done) { done = true; clearTimeout(t); if (callActive && onDone) onDone(); } };
    const t = setTimeout(finish, Math.max(4000, Math.min(25000, text.length * 75)));
    utter.onend = finish;
    utter.onerror = finish;
    setTimeout(() => window.speechSynthesis.speak(utter), 120);
}

function toggleCallMute() {
    callMuted = !callMuted;
    const btn = document.getElementById("callMuteBtn");
    if (callMuted) { isListening = false; if (recognition) try { recognition.abort(); } catch (e) {} setCallState("Microphone Muted", "#fda4af"); btn.innerText = "Unmute"; }
    else { btn.innerText = "Mute"; listenNextTurn(); }
}

function interruptAiSpeech() {
    if ("speechSynthesis" in window) window.speechSynthesis.cancel();
    isListening = false;
    if (callActive && !callMuted) listenNextTurn();
}

function endKundliCall() {
    callActive = false; isListening = false; clearInterval(callTimer);
    if ("speechSynthesis" in window) window.speechSynthesis.cancel();
    if (recognition) try { recognition.abort(); } catch (e) {}
    const modal = document.getElementById("aiCallModal");
    if (modal) modal.style.display = "none";
}
