let callActive = false, callMuted = false, callSeconds = 0, callTimer = null, recognition = null, isListening = false, isSpeaking = false, cachedVoices = [];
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
    const preferred = prefix === "hi"
        ? ["swara", "google हिन्दी", "google hindi", "lekha", "kalpana", "female", "natural"]
        : ["ava", "aria", "jenny", "emma", "sonia", "libby", "google uk english female", "google us english", "samantha", "karen", "zira", "zosia", "paulina", "female", "natural"];
    for (const kw of preferred) {
        const found = pool.find(v => v.name.toLowerCase().includes(kw) && !v.name.toLowerCase().includes("male"));
        if (found) return found;
    }
    return pool.find(v => !/david|mark|george|daniel|rishi|hemant|madhur|male/i.test(v.name)) || pool[0] || null;
}

function getActiveCallLang() {
    const modalSel = document.getElementById("callLangSelect");
    const pageSel = document.getElementById("inlineAiLang");
    return (modalSel && modalSel.value) || (pageSel && pageSel.value) || "English";
}

function setCallState(text, color) {
    const el = document.getElementById("callStatusText");
    if (el) { el.innerText = text; el.style.color = color || "#34d399"; }
}

function ensureRecognitionInstance() {
    if (recognition) return recognition;
    const SpeechRec = window.SpeechRecognition || window.webkitSpeechRecognition;
    if (!SpeechRec) return null;
    recognition = new SpeechRec();
    recognition.interimResults = true;
    recognition.continuous = false;
    return recognition;
}

function stopMicHard() {
    isListening = false;
    if (recognition) {
        recognition.onresult = null;
        recognition.onend = null;
        recognition.onerror = null;
        try { recognition.abort(); } catch (e) {}
    }
}

function switchCallLanguage(newLang) {
    const pageSel = document.getElementById("inlineAiLang");
    if (pageSel) pageSel.value = newLang;
    if ("speechSynthesis" in window) window.speechSynthesis.cancel();
    isSpeaking = false;
    stopMicHard();
    if (callActive && !callMuted) {
        const msg = newLang === "Hindi" ? "नमस्ते! अब आप हिन्दी में प्रश्न पूछ सकते हैं।" : "Switched to " + newLang + ". Ask your question now.";
        document.getElementById("callTranscriptBox").innerHTML = '<strong style="color:#34d399;">Cosmic Sage:</strong> ' + msg;
        setTimeout(() => listenNextTurn(), 500);
    }
}

function startKundliCall() {
    const modal = document.getElementById("aiCallModal");
    if (modal) modal.style.display = "flex";
    const rec = ensureRecognitionInstance();
    if (!rec) { setCallState("Voice not supported in this browser (use Chrome or Edge)", "#f87171"); return; }
    loadAvailableVoices();
    if ("speechSynthesis" in window) window.speechSynthesis.cancel();
    stopMicHard();
    const startLang = getActiveCallLang();
    const modalSel = document.getElementById("callLangSelect");
    if (modalSel) modalSel.value = startLang;
    callActive = true; callMuted = false; callSeconds = 0; isSpeaking = false;
    document.getElementById("callTimerText").innerText = "00:00";
    const welcomeText = startLang === "Hindi"
        ? "नमस्ते! मैं कॉस्मिक ऋषि हूँ। अपनी कुंडली के बारे में प्रश्न पूछें।"
        : "Namaste! I am Cosmic Sage. Ask any question about your birth chart.";
    document.getElementById("callTranscriptBox").innerHTML = '<strong style="color:#34d399;">Cosmic Sage:</strong> ' + welcomeText;
    clearInterval(callTimer);
    callTimer = setInterval(() => {
        callSeconds++;
        document.getElementById("callTimerText").innerText =
            String(Math.floor(callSeconds / 60)).padStart(2, "0") + ":" + String(callSeconds % 60).padStart(2, "0");
    }, 1000);
    speakCallReply(welcomeText, startLang, listenNextTurn);
}
function listenNextTurn() {
    if (!callActive || callMuted || isListening || isSpeaking) return;
    const rec = ensureRecognitionInstance();
    if (!rec) return;
    const lang = getActiveCallLang();
    rec.lang = LANG_LOCALES[lang] || "en-US";
    rec.continuous = true;
    rec.interimResults = true;

    let finalSpoken = "";
    let lastInterim = "";
    let silenceTimer = null;
    let submitted = false;
    isListening = true;
    setCallState(lang === "Hindi" ? "सुन रही हूँ... पूरा प्रश्न बोलें" : "Listening... Speak your full question", "#34d399");

    const submitFullQuestion = async () => {
        if (submitted || !callActive || callMuted || isSpeaking) return;
        const spoken = (finalSpoken + " " + lastInterim).trim();
        if (!spoken) return;
        submitted = true;
        clearTimeout(silenceTimer);
        stopMicHard();

        const activeLang = getActiveCallLang();
        setCallState(activeLang === "Hindi" ? "कुंडली का विश्लेषण हो रहा है..." : "Cosmic Sage is analyzing chart...", "#fbbf24");
        const hint = activeLang === "Hindi"
            ? " (उत्तर शुद्ध, सरल और मधुर बोलचाल की हिन्दी में 3-4 वाक्यों में दें, बिना किसी अंग्रेजी या मार्कडाउन चिह्न के।)"
            : " (Keep your spoken answer warm, natural, and concise in 3-4 sentences without markdown symbols.)";
        try {
            const res = await fetch("/api/chat", {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({
                    message: spoken + hint,
                    language: activeLang,
                    chart: typeof ACTIVE_CHART !== "undefined" ? ACTIVE_CHART : null,
                    profile_key: typeof HISTORY_KEY !== "undefined" ? HISTORY_KEY : null
                })
            });
            const data = await res.json();
            if (!callActive) return;
            const reply = (data.response || data.error || "Please ask again.").replace(/\*\*/g, "").replace(/\*/g, "");
            const lbl = activeLang === "Hindi" ? "आप:" : "You:";
            document.getElementById("callTranscriptBox").innerHTML =
                '<div style="margin-bottom:8px;"><strong style="color:#fde68a;">' + lbl + '</strong> ' + spoken + '</div>' +
                '<div><strong style="color:#34d399;">Cosmic Sage:</strong> ' + reply + '</div>';
            if (data.success && typeof HISTORY_KEY !== "undefined" && typeof renderKundliHistory === "function") {
                const items = JSON.parse(localStorage.getItem(HISTORY_KEY) || "[]");
                items.push({ q: spoken, a: data.response, time: new Date().toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" }) });
                localStorage.setItem(HISTORY_KEY, JSON.stringify(items.slice(-25)));
                renderKundliHistory();
            }
            speakCallReply(reply, activeLang, listenNextTurn);
        } catch (e) {
            setCallState("Connection issue, retrying...", "#f87171");
            setTimeout(listenNextTurn, 1500);
        }
    };

    rec.onresult = (event) => {
        if (isSpeaking || submitted) return;
        let rebuiltFinal = "";
        let interim = "";
        for (let i = 0; i < event.results.length; i++) {
            const txt = event.results[i][0].transcript;
            if (event.results[i].isFinal) rebuiltFinal += txt + " ";
            else interim += txt;
        }
        finalSpoken = rebuiltFinal.trim();
        lastInterim = interim.trim();
        const live = (finalSpoken + " " + lastInterim).trim();
        if (live) {
            const lbl = lang === "Hindi" ? "आप:" : "You:";
            document.getElementById("callTranscriptBox").innerHTML = '<strong style="color:#fde68a;">' + lbl + '</strong> ' + live;
            clearTimeout(silenceTimer);
            // Wait 1.8 seconds of silence after your last word so you can speak long, multi-part sentences
            silenceTimer = setTimeout(submitFullQuestion, 1800);
        }
    };

    rec.onerror = (ev) => {
        clearTimeout(silenceTimer);
        isListening = false;
        if (!callActive || callMuted || isSpeaking || submitted) return;
        if (ev.error === "not-allowed") { setCallState("Microphone blocked in browser", "#f87171"); return; }
        setTimeout(listenNextTurn, 700);
    };

    rec.onend = () => {
        clearTimeout(silenceTimer);
        isListening = false;
        if (!callActive || callMuted || isSpeaking || submitted) return;
        const spoken = (finalSpoken + " " + lastInterim).trim();
        if (spoken) {
            submitFullQuestion();
        } else {
            setTimeout(listenNextTurn, 400);
        }
    };

    try { rec.start(); } catch (e) { isListening = false; setTimeout(listenNextTurn, 650); }
}
function speakCallReply(text, lang, onDone) {
    if (!callActive || !("speechSynthesis" in window)) return;
    stopMicHard();
    isSpeaking = true;
    window.speechSynthesis.cancel();
    setCallState(lang === "Hindi" ? "Cosmic Sage बोल रही हैं..." : "Cosmic Sage is speaking...", "#fde68a");
    const locale = LANG_LOCALES[lang] || "en-US";
    const utter = new SpeechSynthesisUtterance(text);
    utter.lang = locale;
    const v = pickBestGirlVoice(locale);
    if (v) utter.voice = v;
    utter.pitch = 1.04;
    utter.rate = lang === "Hindi" ? 0.94 : 0.97;

    let done = false;
    const finish = () => {
        if (done) return;
        done = true;
        clearInterval(pollTimer);
        clearTimeout(maxTimer);
        // Wait 850ms after speech ends so speaker room echo dissipates before opening mic
        setTimeout(() => {
            isSpeaking = false;
            if (callActive && !callMuted && onDone) onDone();
        }, 850);
    };

    utter.onend = finish;
    utter.onerror = finish;
    // Poll speechSynthesis.speaking so long Hindi answers finish completely before mic opens
    const pollTimer = setInterval(() => {
        if (!window.speechSynthesis.speaking && !window.speechSynthesis.pending) finish();
    }, 500);
    const maxTimer = setTimeout(finish, Math.max(8000, text.length * 140));
    setTimeout(() => window.speechSynthesis.speak(utter), 150);
}

function toggleCallMute() {
    callMuted = !callMuted;
Use code with caution.
const btn = document.getElementById("callMuteBtn");
if (callMuted) { stopMicHard(); setCallState("Microphone Muted", "#fda4af"); btn.innerText = "Unmute"; }
else { btn.innerText = "Mute"; setTimeout(listenNextTurn, 350); }
}
function interruptAiSpeech() {
if ("speechSynthesis" in window) window.speechSynthesis.cancel();
isSpeaking = false;
stopMicHard();
if (callActive && !callMuted) setTimeout(listenNextTurn, 350);
}
function endKundliCall() {
callActive = false; isSpeaking = false; clearInterval(callTimer);
if ("speechSynthesis" in window) window.speechSynthesis.cancel();
stopMicHard();
const modal = document.getElementById("aiCallModal");
if (modal) modal.style.display = "none";
}

