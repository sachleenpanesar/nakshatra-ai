from __future__ import annotations
import json
import os
import urllib.parse
import urllib.request
from collections.abc import Callable
from datetime import datetime, timezone
from flask import Flask, current_app, jsonify, request
from ..core.dasha_transits import calculate_live_transits, calculate_vimshottari_dasha
from ..core.ephemeris import build_chart
from ..core.matching import match_kundalis as score_match
from ..core.models import BirthData
from ..core.predictions import generate_prediction_signals
from .helpers import load_context, session_id

_API_ROUTES: list[tuple[str, tuple[str, ...], Callable]] = []

def api_route(rule: str, methods: tuple[str, ...] = ("GET",)):
    def decorator(func: Callable) -> Callable:
        _API_ROUTES.append((rule, methods, func))
        return func
    return decorator

def register(app: Flask) -> None:
    for rule, methods, func in _API_ROUTES:
        app.add_url_rule(f"/api{rule}", endpoint=func.__name__, view_func=func, methods=list(methods))

@api_route("/health")
def api_health():
    return jsonify({"status": "healthy", "service": "NakshatraAI Vedic Astrology"})

@api_route("/geocode")
def api_geocode():
    city = (request.args.get("city") or "").strip()
    if not city:
        return jsonify({"success": False, "error": "City name required"}), 400
    presets = {
        "chandigarh": ("Chandigarh, India", 30.7333, 76.7794, 5.5, "Asia/Kolkata"),
        "new delhi": ("New Delhi, India", 28.6139, 77.2090, 5.5, "Asia/Kolkata"),
        "delhi": ("New Delhi, India", 28.6139, 77.2090, 5.5, "Asia/Kolkata"),
        "mumbai": ("Mumbai, India", 19.0760, 72.8777, 5.5, "Asia/Kolkata"),
        "bengaluru": ("Bengaluru, India", 12.9716, 77.5946, 5.5, "Asia/Kolkata"),
        "bangalore": ("Bengaluru, India", 12.9716, 77.5946, 5.5, "Asia/Kolkata"),
        "amritsar": ("Amritsar, India", 31.6340, 74.8723, 5.5, "Asia/Kolkata"),
        "ludhiana": ("Ludhiana, India", 30.9010, 75.8573, 5.5, "Asia/Kolkata"),
        "jalandhar": ("Jalandhar, India", 31.3260, 75.5762, 5.5, "Asia/Kolkata"),
        "mohali": ("Mohali, India", 30.7046, 76.7179, 5.5, "Asia/Kolkata"),
        "panchkula": ("Panchkula, India", 30.6942, 76.8606, 5.5, "Asia/Kolkata"),
        "london": ("London, United Kingdom", 51.5074, -0.1278, 0.0, "Europe/London"),
        "warsaw": ("Warsaw, Poland", 52.2297, 21.0122, 1.0, "Europe/Warsaw"),
        "wroclaw": ("Wroclaw, Poland", 51.1079, 17.0385, 1.0, "Europe/Warsaw"),
        "new york": ("New York, USA", 40.7128, -74.0060, -5.0, "America/New_York"),
        "toronto": ("Toronto, Canada", 43.6532, -79.3832, -5.0, "America/Toronto"),
    }
    key = city.lower()
    if key in presets:
        disp, lat, lon, tz_off, tz_name = presets[key]
        return jsonify({"success": True, "display_name": disp, "latitude": lat, "longitude": lon, "timezone": tz_off, "tz_name": tz_name})
    try:
        params = urllib.parse.urlencode({"q": city, "format": "json", "limit": 1})
        url = "https://openstreetmap.org?" + params
        req = urllib.request.Request(url, headers={"User-Agent": "NakshatraAI/1.0"})
        with urllib.request.urlopen(req, timeout=8) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        if not data:
            return jsonify({"success": False, "error": "City not found"}), 404
        lat = round(float(data[0]["lat"]), 4)
        lon = round(float(data[0]["lon"]), 4)
        parts = [p.strip() for p in data[0].get("display_name", city).split(",") if p.strip() and not any(c.isdigit() for c in p)]
        short_name = ", ".join(parts[:3]) if len(parts) >= 3 else (parts[0] if parts else city)
        from timezonefinder import TimezoneFinder
        import pytz
        tz_name = TimezoneFinder().timezone_at(lat=lat, lng=lon) or "UTC"
        tz_obj = pytz.timezone(tz_name)
        offset_hours = round(tz_obj.utcoffset(datetime(2020, 1, 1)).total_seconds() / 3600.0, 2)
        return jsonify({"success": True, "display_name": short_name, "latitude": lat, "longitude": lon, "timezone": offset_hours, "tz_name": tz_name})
    except Exception as exc:
        return jsonify({"success": False, "error": str(exc)}), 500
@api_route("/chart", ("POST",))
def api_chart():
    payload = request.get_json(silent=True) or {}
    birth = BirthData.from_mapping(payload)
    chart_data = build_chart(birth)
    moon_lon = float(chart_data["Planets"]["Moon"]["longitude"])
    asc_lon = float(chart_data["Ascendant"]["longitude"])
    return jsonify({
        "success": True,
        "chart": chart_data,
        "predictions": generate_prediction_signals(chart_data),
        "dasha": calculate_vimshottari_dasha(float(chart_data["JulianDay"]), moon_lon),
        "transits": calculate_live_transits(asc_lon, moon_lon),
    })

@api_route("/match", ("POST",))
def api_match():
    payload = request.get_json(silent=True) or {}
    boy = BirthData.from_mapping(payload.get("boy") or {}, default_hour=12)
    girl = BirthData.from_mapping(payload.get("girl") or {}, default_hour=12)
    return jsonify({"success": True, "match": score_match(boy, girl)})

@api_route("/prashna", ("POST",))
def api_prashna():

    payload = request.get_json(silent=True) or {}
    question = (payload.get("question") or "").strip()
    language = (payload.get("language") or "English").strip()
    if not question:
        return jsonify({"success": False, "error": "Please enter a question"}), 400
    now = datetime.now(timezone.utc)
    birth = BirthData(
        name="Prashna",
        year=now.year, month=now.month, day=now.day,
        hour=now.hour, minute=now.minute, second=now.second,
        latitude=float(payload.get("latitude", 28.6139)),
        longitude=float(payload.get("longitude", 77.2090)),
        timezone=0.0,
    )
    prashna_chart = build_chart(birth)
    assistant = current_app.extensions.get("ai_assistant")
    answer = "Cosmic Sage AI is unavailable."
    if assistant is not None:
        res = assistant.get_response(
            f"prashna_{session_id()}",
            f"PRASHNA KUNDLI (HORARY ASTROLOGY) QUESTION: {question}. Answer based on the Prashna Ascendant and Moon placement right now.",
            chart=prashna_chart,
            language=language,
        )
        answer = res.get("response", answer)
    return jsonify({
        "success": True,
        "prashna_lagna": f"{prashna_chart['Ascendant']['sign']} ({prashna_chart['Ascendant']['sign_en']}) {prashna_chart['Ascendant']['degree']}°",
        "prashna_moon": f"{prashna_chart['Planets']['Moon']['sign']} ({prashna_chart['Planets']['Moon']['nakshatra']})",
        "timestamp_utc": now.strftime("%Y-%m-%d %H:%M:%S UTC"),
        "answer": answer,
    })

@api_route("/chat", ("POST",))
def api_chat():

    assistant = current_app.extensions.get("ai_assistant")
    if assistant is None:
        return jsonify({"success": False, "error": "AI Assistant unavailable"}), 503
    payload = request.get_json(silent=True) or {}
    message = (payload.get("message") or "").strip()
    language = (payload.get("language") or "English").strip()
    if not message:
        return jsonify({"success": False, "error": "Message cannot be empty"}), 400
    ctx = load_context() or {}
    active_chart = payload.get("chart") or ctx.get("chart")
    active_preds = generate_prediction_signals(active_chart) if payload.get("chart") else ctx.get("predictions")
    chat_sid = f"{session_id()}_{payload.get('profile_key')}" if payload.get("profile_key") else session_id()
    result = assistant.get_response(
        chat_sid,
        message,
        chart=active_chart,
        predictions=active_preds,
        language=language,
    )
    status = 200 if result.get("success") else 500
    return jsonify(result), status

@api_route("/chat/clear", ("POST",))
def api_chat_clear():
    assistant = current_app.extensions.get("ai_assistant")
    if assistant is not None and hasattr(assistant, "clear_session"):
        assistant.clear_session(session_id())
    return jsonify({"success": True})

