from __future__ import annotations
from typing import Any
import swisseph as swe
from .constants import SIGNS, SIGNS_EN
from .ephemeris import sign_index

# Sign lordships (0=Aries .. 11=Pisces)
SIGN_LORDS = {
    0: "Mars", 1: "Venus", 2: "Mercury", 3: "Moon", 4: "Sun", 5: "Mercury",
    6: "Venus", 7: "Mars", 8: "Jupiter", 9: "Saturn", 10: "Saturn", 11: "Jupiter",
}

# Classical Parashari Combustion (Asta) orbs in degrees from Sun
COMBUSTION_ORBS = {
    "Moon": 12.0,
    "Mars": 17.0,
    "Mercury": 14.0,  # 12 deg when retrograde
    "Jupiter": 11.0,
    "Venus": 10.0,    # 8 deg when retrograde
    "Saturn": 15.0,
}

def angular_diff(lon1: float, lon2: float) -> float:
    d = abs((lon1 - lon2) % 360.0)
    return 360.0 - d if d > 180.0 else d

def analyze_lagna_lordships(asc_sign_idx: int) -> dict[str, dict[str, Any]]:
    """Classify each planet as Yogakaraka, Functional Benefic, Neutral, or Functional Malefic (6/8/12 lord)."""
    planet_houses: dict[str, list[int]] = {p: [] for p in ("Sun", "Moon", "Mars", "Mercury", "Jupiter", "Venus", "Saturn")}
    for h in range(1, 13):
        s_idx = (asc_sign_idx + h - 1) % 12
        lord = SIGN_LORDS[s_idx]
        planet_houses[lord].append(h)

    result: dict[str, dict[str, Any]] = {}
    for planet, houses in planet_houses.items():
        h_set = set(houses)
        has_trikona = bool(h_set & {1, 5, 9})
        has_kendra = bool(h_set & {1, 4, 7, 10})
        has_dusthana = bool(h_set & {6, 8, 12})

        if has_trikona and has_kendra and 1 not in h_set:
            role = "Yogakaraka"
            gem_safe = True
            gem_verdict = "Highly Recommended (Yogakaraka — rules both Kendra & Trikona)"
        elif 1 in h_set or (has_trikona and not has_dusthana):
            role = "Functional Benefic"
            gem_safe = True
            gem_verdict = "Safe to Wear (Functional Benefic — rules Trikona/Lagna)"
        elif has_dusthana and not has_trikona:
            role = "Functional Malefic"
            gem_safe = False
            gem_verdict = f"STRICTLY AVOID GEMSTONE (Rules Dusthana House {', '.join(map(str, houses))} — use Mantra & Daan only)"
        else:
            role = "Mixed / Neutral"
            gem_safe = False
            gem_verdict = f"Use Caution (Rules Houses {', '.join(map(str, houses))} — prefer Mantra & Charity over Gemstone)"

        result[planet] = {
            "houses_ruled": houses,
            "role": role,
            "gem_safe": gem_safe,
            "gem_verdict": gem_verdict,
        }

    for node in ("Rahu", "Ketu"):
        result[node] = {
            "houses_ruled": [],
            "role": "Karmic Node",
            "gem_safe": False,
            "gem_verdict": "Avoid Gemstone unless prescribed after deep chart check — use Mantra & Charity",
        }
    return result

def detect_combustion_and_war(chart: dict[str, Any]) -> dict[str, Any]:
    """Detect Combust (Asta) planets near Sun and Planetary War (Graha Yuddha within 1 deg)."""
    planets = chart.get("Planets", {})
    sun_lon = float(planets["Sun"]["longitude"]) if "Sun" in planets else None
    combust_map: dict[str, bool] = {}

    for name, p in planets.items():
        if sun_lon is None or name not in COMBUSTION_ORBS:
            combust_map[name] = False
            continue
        orb = COMBUSTION_ORBS[name]
        if p.get("retrograde") and name in {"Mercury", "Venus"}:
            orb -= 2.0
        dist = angular_diff(float(p["longitude"]), sun_lon)
        combust_map[name] = dist <= orb

    wars: list[dict[str, str]] = []
    war_planets = ["Mars", "Mercury", "Jupiter", "Venus", "Saturn"]
    for i in range(len(war_planets)):
        for j in range(i + 1, len(war_planets)):
            p1, p2 = war_planets[i], war_planets[j]
            if p1 in planets and p2 in planets:
                lon1, lon2 = float(planets[p1]["longitude"]), float(planets[p2]["longitude"])
                diff = angular_diff(lon1, lon2)
                if diff <= 1.0:
                    winner = p1 if lon1 < lon2 else p2
                    wars.append({
                        "pair": f"{p1} vs {p2}",
                        "sep": f"{diff:.2f}°",
                        "note": f"{p1} and {p2} are within {diff:.2f}° (Graha Yuddha); {winner} leads in longitude.",
                    })

    return {"combust": combust_map, "wars": wars}

def compute_bhava_chalit_shifts(chart: dict[str, Any]) -> dict[str, dict[str, Any]]:
    """Compute Equal-Bhava house (centered on exact Ascendant degree) vs Rashi house."""
    asc_lon = float(chart["Ascendant"]["longitude"])
    asc_sign = sign_index(asc_lon)
    shifts: dict[str, dict[str, Any]] = {}
    for name, p in chart.get("Planets", {}).items():
        p_lon = float(p["longitude"])
        rashi_house = (sign_index(p_lon) - asc_sign) % 12 + 1
        # Equal Bhava: House 1 spans [asc_lon - 15 deg, asc_lon + 15 deg]
        offset_from_cusp1 = (p_lon - (asc_lon - 15.0)) % 360.0
        bhava_house = int(offset_from_cusp1 // 30.0) + 1
        shifts[name] = {
            "rashi_house": rashi_house,
            "bhava_house": bhava_house,
            "shifted": rashi_house != bhava_house,
        }
    return shifts

def apply_ayanamsha_offset(chart: dict[str, Any], ayanamsha_mode: str = "lahiri") -> dict[str, Any]:
    """Adjust sidereal longitudes if user selects Raman Ayanamsha (~1.44 deg difference from Lahiri)."""
    if ayanamsha_mode.lower() != "raman":
        chart["_ayanamsha"] = "Lahiri (Chitrapaksha)"
        return chart
    # Raman ayanamsha is ~1 deg 26 min less than Lahiri, so sidereal longitudes increase by ~1.44 deg
    delta = 1.44
    chart["_ayanamsha"] = "B.V. Raman"
    for key in ("Ascendant",):
        if key in chart:
            new_lon = (float(chart[key]["longitude"]) + delta) % 360.0
            s_idx = sign_index(new_lon)
            chart[key]["longitude"] = round(new_lon, 4)
            chart[key]["degree"] = round(new_lon % 30.0, 2)
            chart[key]["sign"] = SIGNS[s_idx]
            chart[key]["sign_en"] = SIGNS_EN[s_idx]
    for p in chart.get("Planets", {}).values():
        new_lon = (float(p["longitude"]) + delta) % 360.0
        s_idx = sign_index(new_lon)
        p["longitude"] = round(new_lon, 4)
        p["degree"] = round(new_lon % 30.0, 2)
        p["sign"] = SIGNS[s_idx]
        p["sign_en"] = SIGNS_EN[s_idx]
    return chart
