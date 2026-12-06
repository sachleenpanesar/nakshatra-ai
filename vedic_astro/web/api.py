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

INDIA_MAJOR_CITIES = [
    ("New Delhi", "Delhi", 28.6139, 77.2090), ("Mumbai", "Maharashtra", 19.0760, 72.8777),
    ("Bengaluru", "Karnataka", 12.9716, 77.5946), ("Hyderabad", "Telangana", 17.3850, 78.4867),
    ("Chennai", "Tamil Nadu", 13.0827, 80.2707), ("Kolkata", "West Bengal", 22.5726, 88.3639),
    ("Pune", "Maharashtra", 18.5204, 73.8567), ("Ahmedabad", "Gujarat", 23.0225, 72.5714),
    ("Jaipur", "Rajasthan", 26.9124, 75.7873), ("Lucknow", "Uttar Pradesh", 26.8467, 80.9462),
    ("Chandigarh", "Chandigarh", 30.7333, 76.7794), ("Amritsar", "Punjab", 31.6340, 74.8723),
    ("Ludhiana", "Punjab", 30.9010, 75.8573), ("Jalandhar", "Punjab", 31.3260, 75.5762),
    ("Hoshiarpur", "Punjab", 31.5143, 75.9115), ("Garhshankar", "Punjab", 31.2156, 76.1419), ("Garshankar", "Punjab", 31.2156, 76.1419), ("Dasuya", "Punjab", 31.8152, 75.6570), ("Mukerian", "Punjab", 31.9546, 75.6163), ("Phagwara", "Punjab", 31.2240, 75.7708), ("Nawanshahr", "Punjab", 31.1256, 76.1186), ("Anandpur Sahib", "Punjab", 31.2359, 76.4988), ("Patiala", "Punjab", 30.3398, 76.3869),
    ("Bathinda", "Punjab", 30.2110, 74.9455), ("Mohali", "Punjab", 30.7046, 76.7179),
    ("Pathankot", "Punjab", 32.2643, 75.6421), ("Moga", "Punjab", 30.8230, 75.1734),
    ("Gurugram", "Haryana", 28.4595, 77.0266), ("Faridabad", "Haryana", 28.4089, 77.3178),
    ("Panipat", "Haryana", 29.3909, 76.9635), ("Ambala", "Haryana", 30.3782, 76.7767),
    ("Karnal", "Haryana", 29.6857, 76.9905), ("Hisar", "Haryana", 29.1492, 75.7217),
    ("Rohtak", "Haryana", 28.8955, 76.6066), ("Panchkula", "Haryana", 30.6942, 76.8606),
    ("Shimla", "Himachal Pradesh", 31.1048, 77.1734), ("Dharamshala", "Himachal Pradesh", 32.2190, 76.3234),
    ("Manali", "Himachal Pradesh", 32.2432, 77.1892), ("Solan", "Himachal Pradesh", 30.9045, 77.0967),
    ("Dehradun", "Uttarakhand", 30.3165, 78.0322), ("Haridwar", "Uttarakhand", 29.9457, 78.1642),
    ("Rishikesh", "Uttarakhand", 30.0869, 78.2676), ("Nainital", "Uttarakhand", 29.3919, 79.4542),
    ("Srinagar", "Jammu and Kashmir", 34.0837, 74.7973), ("Jammu", "Jammu and Kashmir", 32.7266, 74.8570),
    ("Leh", "Ladakh", 34.1526, 77.5771), ("Kanpur", "Uttar Pradesh", 26.4499, 80.3319),
    ("Varanasi", "Uttar Pradesh", 25.3176, 82.9739), ("Agra", "Uttar Pradesh", 27.1767, 78.0081),
    ("Prayagraj", "Uttar Pradesh", 25.4358, 81.8463), ("Noida", "Uttar Pradesh", 28.5355, 77.3910),
    ("Ghaziabad", "Uttar Pradesh", 28.6692, 77.4538), ("Meerut", "Uttar Pradesh", 28.9845, 77.7064),
    ("Gorakhpur", "Uttar Pradesh", 26.7606, 83.3732), ("Mathura", "Uttar Pradesh", 27.4924, 77.6737),
    ("Ayodhya", "Uttar Pradesh", 26.7922, 82.1998), ("Patna", "Bihar", 25.5941, 85.1376),
    ("Gaya", "Bihar", 24.7914, 85.0002), ("Bhagalpur", "Bihar", 25.2425, 86.9842),
    ("Ranchi", "Jharkhand", 23.3441, 85.3096), ("Jamshedpur", "Jharkhand", 22.8046, 86.2029),
    ("Dhanbad", "Jharkhand", 23.7957, 86.4304), ("Bhubaneswar", "Odisha", 20.2961, 85.8245),
    ("Cuttack", "Odisha", 20.4625, 85.8830), ("Puri", "Odisha", 19.8135, 85.8312),
    ("Raipur", "Chhattisgarh", 21.2514, 81.6296), ("Bilaspur", "Chhattisgarh", 22.0797, 82.1409),
    ("Bhopal", "Madhya Pradesh", 23.2599, 77.4126), ("Indore", "Madhya Pradesh", 22.7196, 75.8577),
    ("Jabalpur", "Madhya Pradesh", 23.1815, 79.9864), ("Gwalior", "Madhya Pradesh", 26.2183, 78.1828),
    ("Ujjain", "Madhya Pradesh", 23.1765, 75.7885), ("Jodhpur", "Rajasthan", 26.2389, 73.0243),
    ("Udaipur", "Rajasthan", 24.5854, 73.7125), ("Kota", "Rajasthan", 25.2138, 75.8648),
    ("Ajmer", "Rajasthan", 26.4499, 74.6399), ("Bikaner", "Rajasthan", 28.0229, 73.3119),
    ("Surat", "Gujarat", 21.1702, 72.8311), ("Vadodara", "Gujarat", 22.3072, 73.1812),
    ("Rajkot", "Gujarat", 22.3039, 70.8022), ("Gandhinagar", "Gujarat", 23.2156, 72.6369),
    ("Nagpur", "Maharashtra", 21.1458, 79.0882), ("Nashik", "Maharashtra", 19.9975, 73.7898),
    ("Aurangabad", "Maharashtra", 19.8762, 75.3433), ("Thane", "Maharashtra", 19.2183, 72.9781),
    ("Panaji", "Goa", 15.4909, 73.8278), ("Margao", "Goa", 15.2832, 73.9862),
    ("Visakhapatnam", "Andhra Pradesh", 17.6868, 83.2185), ("Vijayawada", "Andhra Pradesh", 16.5062, 80.6480),
    ("Tirupati", "Andhra Pradesh", 13.6288, 79.4192), ("Warangal", "Telangana", 17.9689, 79.5941),
    ("Mysuru", "Karnataka", 12.2958, 76.6394), ("Mangaluru", "Karnataka", 12.9141, 74.8560),
    ("Hubballi", "Karnataka", 15.3647, 75.1240), ("Thiruvananthapuram", "Kerala", 8.5241, 76.9366),
    ("Kochi", "Kerala", 9.9312, 76.2673), ("Kozhikode", "Kerala", 11.2588, 75.7804),
    ("Coimbatore", "Tamil Nadu", 11.0168, 76.9558), ("Madurai", "Tamil Nadu", 9.9252, 78.1198),
    ("Tiruchirappalli", "Tamil Nadu", 10.7905, 78.7047), ("Puducherry", "Puducherry", 11.9416, 79.8083),
    ("Guwahati", "Assam", 26.1445, 91.7362), ("Silchar", "Assam", 24.8333, 92.7789),
    ("Shillong", "Meghalaya", 25.5788, 91.8933), ("Imphal", "Manipur", 24.8170, 93.9368),
    ("Agartala", "Tripura", 23.8315, 91.2868), ("Aizawl", "Mizoram", 23.7271, 92.7176),
    ("Kohima", "Nagaland", 25.6751, 94.1086), ("Itanagar", "Arunachal Pradesh", 27.0844, 93.6053),
    ("Gangtok", "Sikkim", 27.3389, 88.6065), ("Port Blair", "Andaman and Nicobar Islands", 11.6234, 92.7265),
    ("Silvassa", "Dadra and Nagar Haveli and Daman and Diu", 20.2766, 73.0083), ("Kavaratti", "Lakshadweep", 10.5593, 72.6358),
]

def _fetch_meteo(name_query: str, count: int = 8) -> list[dict]:
    host = ".".join(["geocoding-api", "open-meteo", "com"])
    params = urllib.parse.urlencode({"name": name_query, "count": count, "language": "en", "format": "json"})
    url = urllib.parse.urlunparse(("https", host, "/v1/search", "", params, ""))
    req = urllib.request.Request(url, headers={"Accept": "application/json", "User-Agent": "NakshatraAI/1.0"})
    with urllib.request.urlopen(req, timeout=8) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    return data.get("results") or []

def _search_open_meteo(query: str, count: int = 8) -> list[dict]:
    results = _fetch_meteo(query, count=count)
    if not results and "," not in query:
        results = _fetch_meteo(f"{query}, Punjab, India", count=count)
    if not results and "," not in query:
        results = _fetch_meteo(f"{query}, India", count=count)
    india_first = [r for r in results if (r.get("country_code") or "").upper() == "IN"]
    punjab_first = [r for r in india_first if "punjab" in (r.get("admin1") or "").lower()]
    other_india = [r for r in india_first if "punjab" not in (r.get("admin1") or "").lower()]
    others = [r for r in results if (r.get("country_code") or "").upper() != "IN"]
    return punjab_first + other_india + others

def _format_location(hit: dict) -> str:
    parts = [
        hit.get("name", ""),
        hit.get("admin2", ""),
        hit.get("admin1", ""),
        hit.get("country", ""),
    ]
    return ", ".join(dict.fromkeys(p.strip() for p in parts if p and p.strip()))

@api_route("/cities")
def api_cities():
    q = (request.args.get("q") or "").strip()
    if len(q) < 2:
        return jsonify({"results": []})
    matches = []
    try:
        for hit in _search_open_meteo(q, count=10):
            matches.append({
                "display_name": _format_location(hit),
                "latitude": round(float(hit["latitude"]), 4),
                "longitude": round(float(hit["longitude"]), 4),
                "tz_name": hit.get("timezone") or "Asia/Kolkata",
            })
    except Exception:
        ql = q.lower()
        for cname, state, lat, lon in INDIA_MAJOR_CITIES:
            if ql in cname.lower() or ql in state.lower():
                matches.append({
                    "display_name": f"{cname}, {state}, India",
                    "latitude": lat,
                    "longitude": lon,
                    "tz_name": "Asia/Kolkata",
                })
    return jsonify({"results": matches[:8]})

@api_route("/geocode")
def api_geocode():
    city = (request.args.get("city") or "").strip()
    if not city:
        return jsonify({"success": False, "error": "City or village name required"}), 400
    ql = city.lower()
    for cname, state, lat, lon in INDIA_MAJOR_CITIES:
        if ql == cname.lower() or ql == f"{cname.lower()}, {state.lower()}":
            return jsonify({
                "success": True,
                "display_name": f"{cname}, {state}, India",
                "latitude": lat,
                "longitude": lon,
                "timezone": 5.5,
                "tz_name": "Asia/Kolkata",
            })
    try:
        results = _search_open_meteo(city, count=5)
        if not results:
            return jsonify({"success": False, "error": "Village or city not found"}), 404
        hit = results[0]
        lat = round(float(hit["latitude"]), 4)
        lon = round(float(hit["longitude"]), 4)
        short_name = _format_location(hit)
        tz_name = hit.get("timezone") or "UTC"

        import pytz
        tz_obj = pytz.timezone(tz_name)
        offset_hours = round(tz_obj.utcoffset(datetime(2020, 1, 1)).total_seconds() / 3600.0, 2)
        return jsonify({
            "success": True,
            "display_name": short_name,
            "latitude": lat,
            "longitude": lon,
            "timezone": offset_hours,
            "tz_name": tz_name,
        })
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
        (message + " [NOTE: Exact birth time is unknown; chart was cast at 12:00 PM Noon. Prioritize Chandra Lagna (Moon Sign) as the 1st house, planetary signs, Nakshatra, and Vimshottari Dasha rather than Ascendant-specific house degrees.]" if (active_chart or {}).get("_unknown_time") else message),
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

@api_route("/match-chat", ("POST",))
def api_match_chat():
    assistant = current_app.extensions.get("ai_assistant")
    if assistant is None:
        return jsonify({"success": False, "error": "AI Assistant unavailable"}), 503
    payload = request.get_json(silent=True) or {}
    question = (payload.get("question") or "").strip()
    language = (payload.get("language") or "English").strip()
    summary = (payload.get("summary") or "").strip()
    if not question:
        return jsonify({"success": False, "error": "Question cannot be empty"}), 400
    prompt = (
        f"VEDIC KUNDALI MATCHING SYNASTRY CONTEXT:\n{summary}\n\n"
        f"COUPLE QUESTION: {question}\n"
        "Provide a warm, practical, classical Vedic astrology answer referencing their Gun Milan scores, Nadi/Bhakoot status, and Manglik alignment."
    )
    result = assistant.get_response(f"match_{session_id()}", prompt, language=language)
    return jsonify(result), (200 if result.get("success") else 500)

