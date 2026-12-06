from __future__ import annotations
from datetime import datetime, timedelta, timezone
from typing import Any
import swisseph as swe
from .charts_svg import RAHU_KAAL
from .constants import NAKSHATRAS
from .ephemeris import nakshatra_of, panchanga, planet_positions, sign_index
from .yogas_dignity import DEBILITATION_SIGN, EXALTATION_SIGN, OWN_SIGNS

DIGBALA_HOUSE = {"Jupiter": 1, "Mercury": 1, "Moon": 4, "Venus": 4, "Saturn": 7, "Sun": 10, "Mars": 10}
FAVORABLE_NAKSHATRAS = {
    "business": {0, 3, 6, 7, 10, 12, 13, 16, 20, 21, 22, 25, 26},
    "travel": {0, 4, 6, 7, 12, 14, 16, 21, 22, 26},
    "marriage": {3, 4, 6, 10, 11, 12, 14, 16, 18, 20, 25, 26},
    "contract": {0, 3, 6, 7, 10, 11, 12, 14, 16, 20, 21, 25, 26},
}
GOOD_TITHIS = {2, 3, 5, 7, 10, 11, 12, 13}

def compute_shadbala_scores(chart: dict[str, Any], d9_chart: dict[str, Any], combust_map: dict[str, bool] | None = None) -> dict[str, dict[str, Any]]:
    asc_idx = sign_index(float(chart["Ascendant"]["longitude"]))
    d9_planets = d9_chart.get("Planets", {})
    combust_map = combust_map or {}
    scores: dict[str, dict[str, Any]] = {}

    for name, p in chart.get("Planets", {}).items():
        s_idx = sign_index(float(p["longitude"]))
        house = (s_idx - asc_idx) % 12 + 1
        score = 45
        factors: list[str] = []

        if EXALTATION_SIGN.get(name) == s_idx:
            score += 28
            factors.append("Exalted (+28)")
        elif s_idx in OWN_SIGNS.get(name, set()):
            score += 20
            factors.append("Own Sign (+20)")
        elif DEBILITATION_SIGN.get(name) == s_idx:
            score -= 22
            factors.append("Debilitated (-22)")

        if combust_map.get(name):
            score -= 16
            factors.append("Combust Asta (-16)")

        ideal_h = DIGBALA_HOUSE.get(name)
        if ideal_h is not None:
            dist = min((house - ideal_h) % 12, (ideal_h - house) % 12)
            if dist == 0:
                score += 15
                factors.append(f"Full Digbala H{house} (+15)")
            elif dist <= 2:
                score += 8
                factors.append("Near Digbala (+8)")

        if p.get("retrograde") and name not in {"Rahu", "Ketu", "Sun", "Moon"}:
            score += 12
            factors.append("Cheshta Bala Rx (+12)")

        if d9_planets.get(name, {}).get("sign_index") == s_idx:
            score += 12
            factors.append("Vargottama (+12)")

        if house in {1, 4, 5, 7, 9, 10}:
            score += 6
            factors.append(f"Kendra/Trikona H{house} (+6)")

        final_pct = max(10, min(98, score))
        tier = "Very Strong" if final_pct >= 75 else ("Strong" if final_pct >= 55 else ("Moderate" if final_pct >= 38 else "Weak"))
        scores[name] = {"percent": final_pct, "tier": tier, "factors": ", ".join(factors) if factors else "Balanced baseline"}
    return scores

def find_auspicious_muhurtas(activity: str = "business", days: int = 7) -> list[dict[str, Any]]:
    act_key = activity if activity in FAVORABLE_NAKSHATRAS else "business"
    fav_naks = FAVORABLE_NAKSHATRAS[act_key]
    now = datetime.now(timezone.utc)
    results: list[dict[str, Any]] = []
    for offset in range(days):
        dt = now + timedelta(days=offset)
        jd = swe.julday(dt.year, dt.month, dt.day, 9.0)
        p = panchanga(jd)
        moon_lon = float(planet_positions(jd)["Moon"]["longitude"])
        nak_idx, _, _ = nakshatra_of(moon_lon)
        tithi_num = ((p["Tithi_Index"] - 1) % 15) + 1
        score = 50
        reasons: list[str] = []
        if nak_idx in fav_naks:
            score += 28
            reasons.append(f"{NAKSHATRAS[nak_idx]} Nakshatra favors {act_key}")
        if tithi_num in GOOD_TITHIS:
            score += 17
            reasons.append(f"{p['Tithi']} is auspicious")
        if dt.weekday() in {0, 2, 3, 4}:
            score += 8
            reasons.append(f"{dt.strftime('%A')} benefic weekday")
        rating = "Highly Auspicious" if score >= 85 else ("Favorable" if score >= 68 else "Neutral")
        results.append({
            "date": dt.strftime("%Y-%m-%d"), "weekday": dt.strftime("%A"),
            "tithi": p["Tithi"], "nakshatra": p["Nakshatra"], "yoga": p["Yoga"],
            "rahu_kaal": RAHU_KAAL.get(dt.weekday(), "12:00 - 13:30"),
            "score": min(99, score), "rating": rating,
            "notes": "; ".join(reasons) if reasons else "Routine day; avoid Rahu Kaal window.",
        })
    return results
