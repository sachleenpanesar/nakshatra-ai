from __future__ import annotations
from typing import Any
from .ephemeris import sign_index

# Sidereal sign indices: 0=Aries, 1=Taurus, 2=Gemini, 3=Cancer, 4=Leo, 5=Virgo,
# 6=Libra, 7=Scorpio, 8=Sagittarius, 9=Capricorn, 10=Aquarius, 11=Pisces
EXALTATION_SIGN = {
    "Sun": 0, "Moon": 1, "Mars": 9, "Mercury": 5, "Jupiter": 3, "Venus": 11, "Saturn": 6
}
DEBILITATION_SIGN = {
    "Sun": 6, "Moon": 7, "Mars": 3, "Mercury": 11, "Jupiter": 9, "Venus": 5, "Saturn": 0
}
OWN_SIGNS = {
    "Sun": {4},
    "Moon": {3},
    "Mars": {0, 7},
    "Mercury": {2, 5},
    "Jupiter": {8, 11},
    "Venus": {1, 6},
    "Saturn": {9, 10},
}

def compute_planetary_dignities(chart: dict[str, Any], d9_chart: dict[str, Any]) -> dict[str, list[str]]:
    """Return dignity badges (Exalted, Own Sign, Debilitated, Vargottama) per planet."""
    badges: dict[str, list[str]] = {}
    d9_planets = d9_chart.get("Planets", {})
    for name, p in chart.get("Planets", {}).items():
        p_badges: list[str] = []
        s_idx = sign_index(float(p["longitude"]))
        if EXALTATION_SIGN.get(name) == s_idx:
            p_badges.append("Exalted")
        elif DEBILITATION_SIGN.get(name) == s_idx:
            p_badges.append("Debilitated")
        elif s_idx in OWN_SIGNS.get(name, set()):
            p_badges.append("Own Sign")

        d9_idx = d9_planets.get(name, {}).get("sign_index")
        if d9_idx is not None and d9_idx == s_idx:
            p_badges.append("Vargottama")
        badges[name] = p_badges
    return badges

def detect_yogas_and_sade_sati(chart: dict[str, Any], transits: dict[str, Any]) -> dict[str, Any]:
    """Detect classical Vedic Yogas, Doshas, and active Saturn Sade Sati."""
    planets = chart.get("Planets", {})
    asc_idx = sign_index(float(chart["Ascendant"]["longitude"]))
    s_idx = {name: sign_index(float(p["longitude"])) for name, p in planets.items()}
    house_lagna = {name: (idx - asc_idx) % 12 + 1 for name, idx in s_idx.items()}

    yogas: list[dict[str, str]] = []

    # 1. Gajakesari Yoga (Jupiter in Kendra 1, 4, 7, 10 from Moon)
    if "Jupiter" in s_idx and "Moon" in s_idx:
        jup_from_moon = (s_idx["Jupiter"] - s_idx["Moon"]) % 12 + 1
        if jup_from_moon in {1, 4, 7, 10}:
            yogas.append({
                "name": "Gajakesari Yoga",
                "type": "Auspicious",
                "desc": "Jupiter is in a Kendra (1/4/7/10) from the Moon, bestowing wisdom, reputation, and resilience.",
            })

    # 2. Budhaditya Yoga (Sun and Mercury in the same sign)
    if "Sun" in s_idx and "Mercury" in s_idx and s_idx["Sun"] == s_idx["Mercury"]:
        yogas.append({
            "name": "Budhaditya Yoga",
            "type": "Auspicious",
            "desc": "Sun and Mercury conjoin, sharpening intellect, analytical skill, and communication.",
        })

    # 3. Pancha Mahapurusha Yogas (Mars, Mercury, Jupiter, Venus, Saturn in Own/Exalted sign in Kendra 1,4,7,10)
    mahapurusha_names = {
        "Mars": "Ruchaka Yoga",
        "Mercury": "Bhadra Yoga",
        "Jupiter": "Hamsa Yoga",
        "Venus": "Malavya Yoga",
        "Saturn": "Shasha Yoga",
    }
    for p_name, y_title in mahapurusha_names.items():
        if p_name in s_idx and house_lagna.get(p_name) in {1, 4, 7, 10}:
            if EXALTATION_SIGN.get(p_name) == s_idx[p_name] or s_idx[p_name] in OWN_SIGNS.get(p_name, set()):
                yogas.append({
                    "name": f"{y_title} (Mahapurusha)",
                    "type": "Auspicious",
                    "desc": f"{p_name} occupies an angular Kendra house in dignity, amplifying leadership and strength.",
                })

    # 4. Chandra-Mangala Yoga (Moon and Mars conjoined)
    if "Moon" in s_idx and "Mars" in s_idx and s_idx["Moon"] == s_idx["Mars"]:
        yogas.append({
            "name": "Chandra-Mangala Yoga",
            "type": "Auspicious",
            "desc": "Moon and Mars unite, creating strong drive, enterprise, and financial initiative.",
        })

    # 5. Manglik (Kuja) Dosha (Mars in 1, 2, 4, 7, 8, 12 from Lagna)
    if house_lagna.get("Mars") in {1, 2, 4, 7, 8, 12}:
        yogas.append({
            "name": f"Manglik Dosha (Mars in House {house_lagna['Mars']})",
            "type": "Caution",
            "desc": "Mars in sensitive houses brings high passion and intensity; check partner chart matching.",
        })

    # 6. Kaal Sarp Dosha check (all 7 planets hemmed between Rahu and Ketu longitudes)
    if "Rahu" in planets and "Ketu" in planets:
        rahu_lon = float(planets["Rahu"]["longitude"])
        ketu_lon = float(planets["Ketu"]["longitude"])
        arc1, arc2 = [], []
        for p_name in ("Sun", "Moon", "Mars", "Mercury", "Jupiter", "Venus", "Saturn"):
            if p_name in planets:
                lon = float(planets[p_name]["longitude"])
                d_from_rahu = (lon - rahu_lon) % 360.0
                rk_span = (ketu_lon - rahu_lon) % 360.0
                arc1.append(d_from_rahu < rk_span)
                arc2.append(d_from_rahu > rk_span)
        if arc1 and (all(arc1) or all(arc2)):
            yogas.append({
                "name": "Kaal Sarp Dosha",
                "type": "Caution",
                "desc": "All seven classical planets lie on one side of the Rahu-Ketu axis, indicating intense karmic focus.",
            })

    # 7. Live Saturn Sade Sati Check (Transit Saturn in 12th, 1st, or 2nd house from Natal Moon)
    saturn_from_moon = transits.get("planets", {}).get("Saturn", {}).get("house_from_moon")
    if saturn_from_moon == 12:
        sade_sati = {"active": True, "phase": "1st Phase (Rising — 12th from Moon)", "advice": "Focus on discipline, patience, and mindful spending."}
    elif saturn_from_moon == 1:
        sade_sati = {"active": True, "phase": "2nd Phase (Peak — Over Natal Moon)", "advice": "Stay grounded, prioritize mental clarity, and honor responsibilities."}
    elif saturn_from_moon == 2:
        sade_sati = {"active": True, "phase": "3rd Phase (Setting — 2nd from Moon)", "advice": "Consolidate lessons learned and stabilize family and finances."}
    else:
        sade_sati = {"active": False, "phase": "Not Active", "advice": "Transit Saturn is outside your 7.5-year Sade Sati window."}

    return {"yogas": yogas, "sade_sati": sade_sati}
