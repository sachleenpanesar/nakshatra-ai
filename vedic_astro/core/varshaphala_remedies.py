from __future__ import annotations
from datetime import datetime, timedelta, timezone
from typing import Any
import swisseph as swe
from .constants import SIGNS, SIGNS_EN
from .ephemeris import build_chart, planet_positions, sign_index
from .models import BirthData

PLANET_REMEDIES = {
    "Sun": {"mantra": "Om Hram Hreem Hroum Sah Suryaya Namah", "day": "Sunday", "color": "Saffron / Ruby Red", "charity": "Donate wheat, jaggery, or copper on Sundays.", "gem": "Ruby (Manik)"},
    "Moon": {"mantra": "Om Shram Shreem Shroum Sah Chandraya Namah", "day": "Monday", "color": "Pearl White / Silver", "charity": "Donate rice, milk, or white cloth on Mondays.", "gem": "Natural Pearl (Moti)"},
    "Mars": {"mantra": "Om Kram Kreem Kroum Sah Bhaumaya Namah", "day": "Tuesday", "color": "Coral Red / Terracotta", "charity": "Donate red lentils (masoor dal) on Tuesdays.", "gem": "Red Coral (Moonga)"},
    "Mercury": {"mantra": "Om Bram Breem Broum Sah Budhaya Namah", "day": "Wednesday", "color": "Emerald Green", "charity": "Donate green moong beans or books on Wednesdays.", "gem": "Emerald (Panna)"},
    "Jupiter": {"mantra": "Om Gram Greem Groum Sah Gurave Namah", "day": "Thursday", "color": "Turmeric Yellow / Gold", "charity": "Donate turmeric, chana dal, or support teachers on Thursdays.", "gem": "Yellow Sapphire (Pukhraj)"},
    "Venus": {"mantra": "Om Dram Dreem Droum Sah Shukraya Namah", "day": "Friday", "color": "Cream / Pastel Pink", "charity": "Donate white sweets, rice, or fragrant flowers on Fridays.", "gem": "White Sapphire / Opal"},
    "Saturn": {"mantra": "Om Pram Preem Proum Sah Shanaischaraya Namah", "day": "Saturday", "color": "Deep Navy / Indigo", "charity": "Donate black sesame, mustard oil, or serve elders on Saturdays.", "gem": "Blue Sapphire (Neelam)"},
    "Rahu": {"mantra": "Om Bhram Bhreem Bhroum Sah Rahave Namah", "day": "Saturday", "color": "Smoky Grey / Electric Blue", "charity": "Feed birds or donate blankets on Saturday evenings.", "gem": "Hessonite (Gomed)"},
    "Ketu": {"mantra": "Om Sram Sreem Sroum Sah Ketave Namah", "day": "Tuesday / Thursday", "color": "Earthy Ochre", "charity": "Donate sesame or support spiritual causes.", "gem": "Cat's Eye (Lehsunia)"},
}

def build_tailored_remedies(
    shadbala: dict[str, dict[str, Any]],
    dignities: dict[str, list[str]],
    lordships: dict[str, dict[str, Any]],
    combust_map: dict[str, bool],
) -> list[dict[str, Any]]:
    recs: list[dict[str, Any]] = []
    for planet, sb in shadbala.items():
        if planet not in PLANET_REMEDIES:
            continue
        p_dig = dignities.get(planet, [])
        is_combust = combust_map.get(planet, False)
        if sb["percent"] < 54 or "Debilitated" in p_dig or is_combust:
            reasons = []
            if "Debilitated" in p_dig:
                reasons.append("Debilitated")
            if is_combust:
                reasons.append("Combust (Asta)")
            if sb["percent"] < 54:
                reasons.append(f"Shadbala {sb['percent']}%")
            info = PLANET_REMEDIES[planet]
            l_info = lordships.get(planet, {})
            recs.append({
                "planet": planet,
                "reason": " | ".join(reasons),
                "role": l_info.get("role", "Neutral"),
                "gem_safe": bool(l_info.get("gem_safe", False)),
                "gem_name": info["gem"],
                "gem_verdict": l_info.get("gem_verdict", "Use Mantra & Charity"),
                "mantra": info["mantra"],
                "day": info["day"],
                "color": info["color"],
                "charity": info["charity"],
            })
    if not recs:
        for planet in ("Jupiter", "Moon"):
            info = PLANET_REMEDIES[planet]
            l_info = lordships.get(planet, {})
            recs.append({
                "planet": planet,
                "reason": "General Dharma & Clarity",
                "role": l_info.get("role", "Benefic"),
                "gem_safe": bool(l_info.get("gem_safe", False)),
                "gem_name": info["gem"],
                "gem_verdict": l_info.get("gem_verdict", "Mantra & Charity"),
                "mantra": info["mantra"],
                "day": info["day"],
                "color": info["color"],
                "charity": info["charity"],
            })
    return recs

def compute_sade_sati_timeline(natal_moon_lon: float, years_back: int = 12, years_ahead: int = 18) -> list[dict[str, Any]]:
    moon_sign = sign_index(natal_moon_lon)
    ss_signs = {
        (moon_sign - 1) % 12: "1st Phase (Rising)",
        moon_sign: "2nd Phase (Peak)",
        (moon_sign + 1) % 12: "3rd Phase (Setting)",
    }
    now = datetime.now(timezone.utc)
    cursor = now - timedelta(days=int(years_back * 365.25))
    end_limit = now + timedelta(days=int(years_ahead * 365.25))
    windows: list[dict[str, Any]] = []
    active_phase: str | None = None
    phase_start: datetime | None = None

    while cursor <= end_limit:
        jd = swe.julday(cursor.year, cursor.month, cursor.day, 12.0)
        sat_sign = sign_index(float(planet_positions(jd)["Saturn"]["longitude"]))
        phase = ss_signs.get(sat_sign)
        if phase != active_phase:
            if active_phase is not None and phase_start is not None:
                windows.append({
                    "phase": active_phase,
                    "start": phase_start.strftime("%Y-%m-%d"),
                    "end": cursor.strftime("%Y-%m-%d"),
                    "is_current": phase_start <= now <= cursor,
                })
            active_phase = phase
            phase_start = cursor if phase is not None else None
        cursor += timedelta(days=15)

    if active_phase is not None and phase_start is not None:
        windows.append({
            "phase": active_phase,
            "start": phase_start.strftime("%Y-%m-%d"),
            "end": end_limit.strftime("%Y-%m-%d"),
            "is_current": phase_start <= now <= end_limit,
        })
    return windows

def calculate_varshaphala(natal_chart: dict[str, Any], target_year: int, lat: float = 28.6139, lon: float = 77.2090, tz: float = 5.5) -> dict[str, Any]:
    natal_sun_lon = float(natal_chart["Planets"]["Sun"]["longitude"])
    natal_asc_idx = sign_index(float(natal_chart["Ascendant"]["longitude"]))
    by, bm, bd, _ = swe.revjul(float(natal_chart["JulianDay"]))
    age = max(0, target_year - int(by))
    jd = swe.julday(target_year, int(bm), min(28, int(bd)), 12.0)
    for _ in range(12):
        cur_sun = float(planet_positions(jd)["Sun"]["longitude"])
        diff = (natal_sun_lon - cur_sun + 180.0) % 360.0 - 180.0
        if abs(diff) < 1e-5:
            break
        jd += diff / 0.985647
    ry, rm, rd, rhf = swe.revjul(jd)
    rh = int(rhf)
    rmi = int((rhf - rh) * 60)
    rs = int((((rhf - rh) * 60) - rmi) * 60)
    sr_birth = BirthData(
        name=f"Varshaphala {target_year}",
        year=int(ry), month=int(rm), day=int(rd),
        hour=rh, minute=rmi, second=rs,
        latitude=lat, longitude=lon, timezone=0.0,
    )
    sr_chart = build_chart(sr_birth)
    sr_asc_idx = sign_index(float(sr_chart["Ascendant"]["longitude"]))
    muntha_idx = (natal_asc_idx + age) % 12
    muntha_house = (muntha_idx - sr_asc_idx) % 12 + 1
    themes = {
        1: "Personal initiative, vitality, new beginnings, and self-leadership.",
        2: "Wealth accumulation, family harmony, and vocal expression.",
        3: "Courage, short journeys, networking, and skill development.",
        4: "Home, property, emotional peace, and domestic upgrades.",
        5: "Creativity, education, children, and speculative wisdom.",
        6: "Overcoming obstacles, health discipline, and competitive victory.",
        7: "Partnerships, marriage milestones, and public collaborations.",
        8: "Deep transformation, research, inheritance, and inner resilience.",
        9: "Higher learning, long-distance travel, mentors, and dharma.",
        10: "Career elevation, public recognition, and authority.",
        11: "Major gains, fulfillment of ambitions, and influential allies.",
        12: "Spiritual retreat, foreign connections, and releasing old baggage.",
    }
    return {
        "target_year": target_year,
        "age": age,
        "solar_return_utc": f"{int(ry):04d}-{int(rm):02d}-{int(rd):02d} {rh:02d}:{rmi:02d}:{rs:02d} UTC",
        "muntha_sign": f"{SIGNS[muntha_idx]} ({SIGNS_EN[muntha_idx]})",
        "muntha_house": muntha_house,
        "annual_theme": themes.get(muntha_house, ""),
        "chart": sr_chart,
    }
