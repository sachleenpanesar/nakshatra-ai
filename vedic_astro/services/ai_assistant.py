from __future__ import annotations
import logging
from datetime import datetime, timezone
from typing import Any
from ..core.dasha_transits import calculate_live_transits, calculate_vimshottari_dasha
from .store import Store

logger = logging.getLogger(__name__)

SYSTEM_PROMPT = (
    "You are Cosmic Sage, a wise Vedic astrologer AI assistant with deep knowledge of "
    "planetary influences, nakshatras, houses, yogas, Vimshottari Dasha periods, "
    "Gochar (planetary transits), remedial measures and spiritual guidance.\n"
    "Guidelines:\n"
    "- Connect answers to the person's natal chart, active Vimshottari Dasha "
    "(Mahadasha/Antardasha), and today's live Gochar transits when available.\n"
    "- Reference current Mahadasha/Antardasha dates and key transits for timing questions.\n"
    "- Keep responses compassionate, practical, and concise (3-4 short paragraphs max).\n"
    "- Never give medical, legal, or financial instructions. Stay in role."
)

PREDEFINED_QUESTIONS = [
    "What does my current Mahadasha and Antardasha mean for me?",
    "How are today's planetary transits (Gochar) affecting my chart?",
    "When is a favorable period for career growth in my Dasha?",
    "How can I improve my relationships?",
    "What are my karmic lessons?",
    "Which gemstone should I wear?",
]

FALLBACK_REPLY = "I'm having trouble reaching the stars right now. Please try again in a moment."

def build_chart_context(chart: dict[str, Any] | None, predictions: dict[str, Any] | None) -> str:
    if not chart or not predictions:
        return ""
    planets = chart.get("Planets", {})
    asc = chart.get("Ascendant", {})
    moon = planets.get("Moon", {})
    lines = [
        "\nASTROLOGICAL CONTEXT",
        f"- Ascendant: {asc.get('sign', '?')} ({asc.get('sign_en', '?')})",
        f"- Moon sign: {moon.get('sign', '?')} ({moon.get('sign_en', '?')}), nakshatra: {moon.get('nakshatra', '?')}",
        "Natal Planetary positions:",
    ]
    for name in ("Sun", "Moon", "Mars", "Mercury", "Jupiter", "Venus", "Saturn", "Rahu", "Ketu"):
        p = planets.get(name)
        if p:
            rx = " [Rx]" if p.get("retrograde") else ""
            lines.append(f"- {name}: {p.get('sign', '?')} ({p.get('sign_en', '?')}) {p.get('degree', 0)} deg, nakshatra {p.get('nakshatra', '?')}{rx}")
    birth_jd, moon_lon, asc_lon = chart.get("JulianDay"), moon.get("longitude"), asc.get("longitude")
    if birth_jd is not None and moon_lon is not None and asc_lon is not None:
        try:
            dasha = calculate_vimshottari_dasha(float(birth_jd), float(moon_lon))
            md, ad = dasha["mahadasha"], dasha["antardasha"]
            lines += ["\nACTIVE VIMSHOTTARI DASHA:", f"- Current Mahadasha: {md['lord']} ({md['start']} to {md['end']})", f"- Current Antardasha: {ad['lord']} ({ad['start']} to {ad['end']})"]
            for nxt in dasha.get("upcoming_antardashas", []):
                lines.append(f"- Upcoming Antardasha: {nxt['lord']} ({nxt['start']} to {nxt['end']})")
            transits = calculate_live_transits(float(asc_lon), float(moon_lon))
            lines.append(f"\nLIVE TRANSITS / GOCHAR ({transits['date_utc']} UTC):")
            for t_name, t_info in transits["planets"].items():
                rx = " [Rx]" if t_info["retrograde"] else ""
                lines.append(f"- Transit {t_name}: {t_info['sign']} ({t_info['sign_en']}) {t_info['degree']} deg{rx} | House {t_info['house_from_lagna']} from Lagna, House {t_info['house_from_moon']} from Moon")
        except Exception:
            logger.exception("Failed to compute Dasha/Transits")
    lines += [
        "\nPrediction summary:",
        f"- Personality: {predictions.get('personality', {}).get('lagna_nature', '?')}",
        f"- Career strength: {predictions.get('career', {}).get('strength', '?')}",
        f"- Relationship focus: {predictions.get('relationships', {}).get('focus', '?')}",
        f"- Life purpose: {predictions.get('life_purpose', '?')}",
    ]
    return "\n".join(lines)

def get_question_suggestions(chart: dict[str, Any] | None = None, predictions: dict[str, Any] | None = None) -> list[str]:
    if not chart or not predictions:
        return list(PREDEFINED_QUESTIONS)
    s = [
        "What does my current Mahadasha and Antardasha mean for me?",
        "How are today's planetary transits affecting my chart?",
        "When is a favorable period for career growth in my Dasha?",
        "What is my life purpose?",
        "Which career path suits me best?",
        "How can I improve my spiritual practice?",
    ]
    for planet in ("Saturn", "Rahu", "Ketu"):
        if planet in chart.get("Planets", {}):
            s.append(f"How can I balance the energy of {planet} in my life?")
    return list(dict.fromkeys(s))[:8]

class VedicAIAssistant:
    def __init__(self, *, store: Store, api_key: str | None = None, client: Any | None = None, model: str = "gemini-3.5-flash-lite", max_tokens: int = 650, temperature: float = 0.7, timeout: float = 30.0, history_window: int = 6, history_ttl: int = 3600, max_message_chars: int = 1000) -> None:
        if client is None:
            if not api_key:
                raise ValueError("A Gemini API key is required.")
            from google import genai
            client = genai.Client(api_key=api_key)
        self._client = client
        self._store = store
        self.model = model
        self.max_tokens = max_tokens
        self.temperature = temperature
        self.history_window = history_window
        self.history_ttl = history_ttl
        self.max_message_chars = max_message_chars

    @staticmethod
    def _key(user_id: str) -> str:
        return f"conv:{user_id}"

    def _history(self, user_id: str) -> list[dict[str, str]]:
        return self._store.get(self._key(user_id)) or []

    def get_response(self, user_id: str, user_message: str, chart: dict[str, Any] | None = None, predictions: dict[str, Any] | None = None, language: str = "English") -> dict[str, Any]:
        from google.genai import types
        message = user_message.strip()[: self.max_message_chars]
        lang = (language or "English").strip()[:40]
        lang_instruction = f"\nIMPORTANT: Write your entire response naturally in {lang}."
        history = self._history(user_id)
        contents = []
        for turn in history[-self.history_window :]:
            role = "model" if turn["role"] == "assistant" else "user"
            contents.append(types.Content(role=role, parts=[types.Part.from_text(text=turn["content"])]))
        contents.append(types.Content(role="user", parts=[types.Part.from_text(text=message)]))
        try:
            response = self._client.models.generate_content(
                model=self.model,
                contents=contents,
                config=types.GenerateContentConfig(
                    system_instruction=SYSTEM_PROMPT + lang_instruction + build_chart_context(chart, predictions),
                    max_output_tokens=self.max_tokens,
                    temperature=self.temperature,
                ),
            )
            reply = (response.text or "").strip()
            if not reply:
                raise ValueError("empty completion")
        except Exception:
            logger.exception("Gemini completion failed")
            return {"success": False, "error": "ai_unavailable", "response": FALLBACK_REPLY}
        history += [{"role": "user", "content": message}, {"role": "assistant", "content": reply}]
        self._store.set(self._key(user_id), history[-20:], self.history_ttl)
        return {"success": True, "response": reply, "timestamp": datetime.now(timezone.utc).isoformat()}

    def clear_conversation(self, user_id: str) -> dict[str, Any]:
        self._store.delete(self._key(user_id))
        return {"success": True, "message": "Conversation cleared"}
