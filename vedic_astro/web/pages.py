from __future__ import annotations
from collections.abc import Callable
from datetime import datetime, timezone
from flask import Flask, Response, current_app, redirect, render_template, request, url_for
from ..core.charts_svg import build_d9_chart, build_visual_charts, get_today_panchang
from ..core.dasha_transits import calculate_live_transits, calculate_vimshottari_dasha
from ..core.ephemeris import build_chart, sign_index
from ..core.jyotish_precision import (
    analyze_lagna_lordships,
    apply_ayanamsha_offset,
    compute_bhava_chalit_shifts,
    detect_combustion_and_war,
)
from ..core.matching import match_kundalis as score_match
from ..core.models import BirthData
from ..core.predictions import generate_prediction_signals, get_remedies
from ..core.shadbala_muhurta import compute_shadbala_scores, find_auspicious_muhurtas
from ..core.varshaphala_remedies import build_tailored_remedies, calculate_varshaphala, compute_sade_sati_timeline
from ..core.yogas_dignity import compute_planetary_dignities, detect_yogas_and_sade_sati
from ..services.ai_assistant import get_question_suggestions
from ..services.pdf_report import generate_kundli_pdf
from .helpers import load_context, save_context, session_id

_ROUTES: list[tuple[str, tuple[str, ...], Callable]] = []

def route(rule: str, methods: tuple[str, ...] = ("GET",)):
    def decorator(func: Callable) -> Callable:
        _ROUTES.append((rule, methods, func))
        return func
    return decorator

def register(app: Flask) -> None:
    for rule, methods, func in _ROUTES:
        app.add_url_rule(rule, endpoint=func.__name__, view_func=func, methods=list(methods))

@route("/")
def index():
    return render_template("index.html", title="NakshatraAI - Vedic Astrology", today_panchang=get_today_panchang())

@route("/about")
def about():
    return render_template("about.html", title="About - NakshatraAI")

@route("/compatibility")
def compatibility():
    return render_template("compatibility.html", title="Kundali Matching - NakshatraAI")

@route("/prashna")
def prashna():
    return render_template("prashna.html", title="Prashna Kundli (Horary) - NakshatraAI")

@route("/muhurta", ("GET", "POST"))
def muhurta():
    activity = (request.values.get("activity") or "business").strip().lower()
    windows = find_auspicious_muhurtas(activity=activity, days=7)
    return render_template("muhurta.html", title="Muhurta Finder - NakshatraAI", activity=activity, windows=windows)

@route("/varshaphala", ("GET", "POST"))
def varshaphala():
    ctx = load_context()
    current_yr = datetime.now(timezone.utc).year
    years_list = list(range(current_yr - 1, current_yr + 6))
    if request.method == "POST" and request.form.get("month"):
        birth = BirthData.from_mapping(request.form)
        chart_data = build_chart(birth)
        chart_data["_profile_name"] = birth.name or ""
        chart_data["_birth_lat"] = birth.latitude
        chart_data["_birth_lon"] = birth.longitude
        chart_data["_birth_tz"] = birth.timezone; chart_data["_unknown_time"] = bool(params.get("unknown_time"))
        preds = generate_prediction_signals(chart_data)
        save_context(chart_data, preds, get_remedies(preds))
        ctx = {"chart": chart_data}
    if not ctx:
        return render_template("varshaphala.html", title="Varshaphala - NakshatraAI", varsha=None, years_list=years_list, default_year=current_yr)
    try:
        target_year = int(request.values.get("target_year") or request.values.get("year") or current_yr)
    except ValueError:
        target_year = current_yr
    chart_data = ctx["chart"]
    lat = float(chart_data.get("_birth_lat", 28.6139))
    lon = float(chart_data.get("_birth_lon", 77.2090))
    tz = float(chart_data.get("_birth_tz", 5.5))
    varsha = calculate_varshaphala(chart_data, target_year, lat=lat, lon=lon, tz=tz)
    varsha_visuals = build_visual_charts(varsha["chart"])
    return render_template(
        "varshaphala.html",
        title=f"Varshaphala {target_year} - NakshatraAI",
        varsha=varsha, visuals=varsha_visuals,
        name=chart_data.get("_profile_name", ""),
        years_list=years_list, default_year=target_year,
    )

@route("/chart", ("GET", "POST"))
def chart():
    params = request.form if request.method == "POST" else request.args
    if not params.get("year"):
        return redirect(url_for("index"))
    birth = BirthData.from_mapping(params)
    ayanamsha_mode = (params.get("ayanamsha") or "lahiri").strip().lower()
    chart_data = apply_ayanamsha_offset(build_chart(birth), ayanamsha_mode)
    chart_data["_profile_name"] = birth.name or ""
    chart_data["_birth_lat"] = birth.latitude
    chart_data["_birth_lon"] = birth.longitude
    chart_data["_birth_tz"] = birth.timezone; chart_data["_unknown_time"] = bool(params.get("unknown_time"))
    predictions = generate_prediction_signals(chart_data)
    remedies = get_remedies(predictions)
    save_context(chart_data, predictions, remedies)


    asc_lon = float(chart_data["Ascendant"]["longitude"])
    moon_lon = float(chart_data["Planets"]["Moon"]["longitude"])
    dasha = calculate_vimshottari_dasha(float(chart_data["JulianDay"]), moon_lon)
    transits = calculate_live_transits(asc_lon, moon_lon)
    visuals = build_visual_charts(chart_data, transits["planets"])
    dignities = compute_planetary_dignities(chart_data, visuals["d9_chart"])
    yogas_info = detect_yogas_and_sade_sati(chart_data, transits)
    combust_war = detect_combustion_and_war(chart_data)
    bhava_shifts = compute_bhava_chalit_shifts(chart_data)
    lordships = analyze_lagna_lordships(sign_index(asc_lon))
    shadbala = compute_shadbala_scores(chart_data, visuals["d9_chart"], combust_war["combust"])
    sade_sati_timeline = compute_sade_sati_timeline(moon_lon)
    tailored_remedies = build_tailored_remedies(shadbala, dignities, lordships, combust_war["combust"])

    raw_birth = {
        "name": birth.name or "", "ayanamsha": ayanamsha_mode, "unknown_time": ("1" if params.get("unknown_time") else ""),
        "year": birth.year, "month": birth.month, "day": birth.day,
        "hour": birth.hour, "minute": birth.minute, "second": birth.second,
        "latitude": birth.latitude, "longitude": birth.longitude, "timezone": birth.timezone,
    }
    return render_template(
        "chart.html",
        title=f"{birth.name}'s Chart - NakshatraAI" if birth.name else "Your Chart - NakshatraAI",
        name=birth.name, raw_birth=raw_birth,
        birth_details={"date": f"{birth.day:02d}/{birth.month:02d}/{birth.year}", "time": f"{birth.hour:02d}:{birth.minute:02d}:{birth.second:02d}", "timezone": f"GMT{birth.timezone:+.1f}", "latitude": birth.latitude, "longitude": birth.longitude, "ayanamsha": chart_data.get("_ayanamsha", "Lahiri")},
        chart=chart_data, predictions=predictions, remedies=remedies, dasha=dasha, transits=transits, visuals=visuals,
        dignities=dignities, yogas_info=yogas_info, shadbala=shadbala,
        sade_sati_timeline=sade_sati_timeline, tailored_remedies=tailored_remedies,
        combust_war=combust_war, bhava_shifts=bhava_shifts, lordships=lordships,
    )

@route("/download-pdf")
def download_pdf():
    ctx = load_context()
    if not ctx:
        return redirect(url_for("index"))
    chart_data, predictions = ctx["chart"], ctx["predictions"]
    asc_lon = float(chart_data["Ascendant"]["longitude"])
    moon_lon = float(chart_data["Planets"]["Moon"]["longitude"])
    dasha = calculate_vimshottari_dasha(float(chart_data["JulianDay"]), moon_lon)
    transits = calculate_live_transits(asc_lon, moon_lon)
    d9 = build_d9_chart(chart_data)
    dignities = compute_planetary_dignities(chart_data, d9)
    yogas_info = detect_yogas_and_sade_sati(chart_data, transits)
    combust_war = detect_combustion_and_war(chart_data)
    lordships = analyze_lagna_lordships(sign_index(asc_lon))
    shadbala = compute_shadbala_scores(chart_data, d9, combust_war["combust"])
    remedies_list = build_tailored_remedies(shadbala, dignities, lordships, combust_war["combust"])
    ss_status = yogas_info["sade_sati"]["phase"]

    ai_summary = ""
    assistant = current_app.extensions.get("ai_assistant")
    if assistant is not None:
        prompt = (
            "Write a concise 3-paragraph personalized Vedic horoscope reading for my PDF report covering: "
            ("(1) Core Personality & Moon Sign (Chandra Lagna) strengths (note: exact birth time was unknown, so analyze from Moon Sign, Nakshatra, and planetary signs rather than Lagna), (2) Career & Financial Path, and " if chart_data.get("_unknown_time") else "(1) Core Personality & Lagna/Moon strengths, (2) Career & Financial Path, and ")
            f"(3) Current Mahadasha/Antardasha & Saturn transit guidance (Saturn Sade Sati status is {ss_status}; "
            "do NOT say Sade Sati is active if it says Not Active). Plain text only, no markdown asterisks."
        )
        res = assistant.get_response(f"pdf_{session_id()}", prompt, chart=chart_data, predictions=predictions)
        if res.get("success"):
            ai_summary = res.get("response", "").replace("**", "").replace("*", "")

    pdf_bytes = generate_kundli_pdf(
        chart_data, predictions, dasha, d9,
        dignities=dignities, yogas_info=yogas_info, remedies_list=remedies_list,
        ai_summary=ai_summary, name=chart_data.get("_profile_name", ""),
    )
    return Response(pdf_bytes, mimetype="application/pdf", headers={"Content-Disposition": "attachment; filename=NakshatraAI_Kundli_Report.pdf"})

@route("/match", ("POST",))
def match_kundalis():
    boy = BirthData.from_mapping(request.form, prefix="boy_", default_hour=12)
    girl = BirthData.from_mapping(request.form, prefix="girl_", default_hour=12)
    return render_template("match_result.html", title="Matching Results - NakshatraAI", boy_name=boy.name or "Boy", girl_name=girl.name or "Girl", match=score_match(boy, girl))

@route("/predictions")
@route("/predictions/<path:chart_data>")
def show_predictions(chart_data: str | None = None):
    ctx = load_context()
    if not ctx:
        return redirect(url_for("index"))
    return render_template("predictions.html", title="Personal Predictions - NakshatraAI", chart=ctx["chart"], predictions=ctx["predictions"], remedies=ctx["remedies"])

@route("/ai-chat")
def ai_chat():
    session_id()
    ctx = load_context() or {}
    return render_template("ai_chat.html", title="Cosmic Sage AI - NakshatraAI", suggestions=get_question_suggestions(ctx.get("chart"), ctx.get("predictions")), active_chart=ctx.get("chart"))




