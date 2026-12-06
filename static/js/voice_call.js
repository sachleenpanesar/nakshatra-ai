let callActive = false;
let callMuted = false;
let callSeconds = 0;
let callTimer = null;
let recognition = null;
let isListening = false;
let cachedVoices = [];

const LANG_LOCALES = {
    "English": "en-US",
    "Hindi": "hi-IN",
    "Polish": "pl-PL",
    "Tamil": "ta-IN",
    "Spanish": "es-ES"
};

function loadAvailableVoices() {
    if (!("speechSynthesis" in window)) return;
    cachedVoices = window.speechSynthesis.getVoices() || [];
}
if ("speechSynthesis" in window) {
    loadAvailableVoices();
    window.speechSynthesis.onvoiceschanged = loadAvailableVoices;
}

function pickBestGirlVoice(locale) {
    if (!cachedVoices.length) loadAvailableVoices();
    const langPrefix = locale.split("-")[0].toLowerCase();
    const matching = cachedVoices.filter(v => v.lang && v.lang.toLowerCase().startsWith(langPrefix));
    const pool = matching.length ? matching : cachedVoices;
    const preferred = [
        "ava", "aria", "jenny", "emma", "sonia", "libby", "natasha",
        "google uk english female", "google us english", "samantha",
        "karen", "moira", "zira", "hazel", "susan", "lekha", "swara",
        "kalpana", "zosia", "paulina", "monica", "lucia", "female", "natural"
    ];
    for (const kw of preferred) {
        const found = pool.find(v => v.name.toLowerCase().includes(kw) && !v.name.toLowerCase().includes("male"));
        if (found) return found;
    }
    return pool.find(v => !/david|mark|george|daniel|rishi|male/i.test(v.name)) || pool[0] || null;
}

function formatCallTime(sec) {
    return `${String(Math.floor(sec / 60)).padStart(2, "0")}:${String(sec % 60).padStart(2, "0")}`;
}

function setCallState(stateText, color = "#34d399") {
    const el = document.getElementById("callStatusText");
    const orb = document.getElementById("callVoiceOrb");
    if (el) { el.innerText = stateText; el.style.color = color; }
    if (orb) {
        orb.style.boxShadow = stateText.includes("Speaking")
            ? "0 0 45px rgba(245, 158, 11, 0.75)"
            : stateText.includes("Listening")
                ? "0 0 40px rgba(52, 211, 153, 0.7)"
                : "0 0 25px rgba(165, 180, 252, 0.45)";
    }
}

function startKundliCall() {
    const SpeechRec = window.SpeechRecognition || window.webkitSpeechRecognition;
    if (!SpeechRec) {
        alert("Voice calling requires Chrome, Edge, or Safari with microphone access.");
        return;
    }
    loadAvailableVoices();
    window.speechSynthesis.cancel();
    callActive = true;
    callMuted = false;
    callSeconds = 0;
    isListening = false;

    document.getElementById("aiCallModal").style.display = "flex";
    document.getElementById("callTimerText").innerText = "00:00";
    document.getElementById("callTranscriptBox").innerHTML =
        '<span style="color:#fde68a;">Namaste!</span> I am listening to your Kundli question now...';

    clearInterval(callTimer);
    callTimer = setInterval(() => {
        callSeconds++;
        document.getElementById("callTimerText").innerText = formatCallTime(callSeconds);
    }, 1000);

    // Start listening immediately so there is zero delay or speechSynthesis lockup
    listenNextTurn();
}

function listenNextTurn() {
    if (!callActive || callMuted || isListening) return;
    const SpeechRec = window.SpeechRecognition || window.webkitSpeechRecognition;
    if (!SpeechRec) return;

    if (recognition) {
        try { recognition.abort(); } catch (e) {}
    }

    const lang = document.getElementById("inlineAiLang").value || "English";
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
            if (event.results[i].isFinal) finalSpoken += txt;
            else interim += txt;
        }
        const liveText = (finalSpoken || interim).trim();
        if (liveText) {
            document.getElementById("callTranscriptBox").innerHTML =
                `<strong style="color:#fde68a;">You:</strong> ${liveText}`;
        }
    };

    recognition.onerror = (ev) => {
        isListening = false;
        if (!callActive || callMuted) return;
        if (ev.error === "not-allowed") {
            setCallState("Microphone permission blocked in browser", "#f87171");
            return;
        }
        setTimeout(() => listenNextTurn(), 700);
    };

    recognition.onend = async () => {
        isListening = false;
        if (!callActive || callMuted) return;
        const spoken = finalSpoken.trim();
        if (!spoken) {
            // Keep listening seamlessly if user paused before speaking
            setTimeout(() => listenNextTurn(), 400);
            return;
        }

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

    try {
        recognition.start();
    } catch (e) {
        isListening = false;
        setTimeout(() => listenNextTurn(), 800);
    }
}

function speakCallReply(text, lang, onDone) {
    if (!callActive) return;
    window.speechSynthesis.cancel();
    setCallState("Cosmic Sage is speaking...", "#fde68a");

    const locale = LANG_LOCALES[lang] || "en-US";
    const utter = new SpeechSynthesisUtterance(text);
    utter.lang = locale;
    const chosenVoice = pickBestGirlVoice(locale);
    if (chosenVoice) utter.voice = chosenVoice;
    utter.pitch = 1.04;
    utter.rate = 0.97;

    let finished = false;
    const finishTurn = () => {
        if (finished) return;
        finished = true;
        clearTimeout(safetyTimer);
        if (callActive && onDone) onDone();
    };

    // Safety fallback timer so the call NEVER gets stuck even if browser drops onend
    const estimatedMs = Math.max(4000, Math.min(25000, text.length * 75));
    const safetyTimer = setTimeout(finishTurn, estimatedMs);

    utter.onend = finishTurn;
    utter.onerror = finishTurn;
    setTimeout(() => window.speechSynthesis.speak(utter), 120);
}

function toggleCallMute() {
    callMuted = !callMuted;
    const btn = document.getElementById("callMuteBtn");
    if (callMuted) {
        isListening = false;
        if (recognition) try { recognition.abort(); } catch (e) {}
        setCallState("Microphone Muted", "#fda4af");
        btn.innerHTML = '<i class="fas fa-microphone-slash"></i> Unmute';
    } else {
        btn.innerHTML = '<i class="fas fa-microphone"></i> Mute';
        listenNextTurn();
    }
}

function interruptAiSpeech() {
    window.speechSynthesis.cancel();
    isListening = false;
    if (callActive && !callMuted) listenNextTurn();
}

function endKundliCall() {
    callActive = false;
    isListening = false;
    clearInterval(callTimer);
    window.speechSynthesis.cancel();
    if (recognition) try { recognition.abort(); } catch (e) {}
    document.getElementById("aiCallModal").style.display = "none";
}
        }
    };

    try { recognition.start(); } catch (e) { isListening = false; setTimeout(() => listenNextTurn(), 800); }
}

function speakCallReply(text, lang, onDone) {
    if (!callActive) return;
    window.speechSynthesis.cancel();
    setCallState("Cosmic Sage is speaking...", "#fde68a");
    const locale = LANG_LOCALES[lang] || "en-US";
    const utter = new SpeechSynthesisUtterance(text);
    utter.lang = locale;
    const chosenVoice = pickBestGirlVoice(locale);
    if (chosenVoice) utter.voice = chosenVoice;
    utter.pitch = 1.04;
    utter.rate = 0.97;

    let finished = false;
    const finishTurn = () => {
        if (finished) return;
        finished = true;
        clearTimeout(safetyTimer);
        if (callActive && onDone) onDone();
    };
    const safetyTimer = setTimeout(finishTurn, Math.max(4000, Math.min(25000, text.length * 75)));
    utter.onend = finishTurn;
    utter.onerror = finishTurn;
    setTimeout(() => window.speechSynthesis.speak(utter), 120);
}

function toggleCallMute() {
    callMuted = !callMuted;
    const btn = document.getElementById("callMuteBtn");
    if (callMuted) {
        isListening = false;
        if (recognition) try { recognition.abort(); } catch (e) {}
        setCallState("Microphone Muted", "#fda4af");
        btn.innerHTML = '<i class="fas fa-microphone-slash"></i> Unmute';
    } else {
        btn.innerHTML = '<i class="fas fa-microphone"></i> Mute';
        listenNextTurn();
    }
}

function interruptAiSpeech() {
    window.speechSynthesis.cancel();
    isListening = false;
    if (callActive && !callMuted) listenNextTurn();
}

function endKundliCall() {
    callActive = false;
    isListening = false;
    clearInterval(callTimer);
    window.speechSynthesis.cancel();
    if (recognition) try { recognition.abort(); } catch (e) {}
    document.getElementById("aiCallModal").style.display = "none";
}
