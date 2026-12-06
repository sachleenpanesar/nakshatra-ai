from __future__ import annotations
from datetime import datetime, timezone
from typing import Any
import swisseph as swe
from .constants import SIGNS, SIGNS_EN
from .ephemeris import panchanga, planet_positions, sign_index

SHORT_NAMES = {
    "Ascendant": "Asc", "Sun": "Su", "Moon": "Mo", "Mars": "Ma",
    "Mercury": "Me", "Jupiter": "Ju", "Venus": "Ve", "Saturn": "Sa",
    "Rahu": "Ra", "Ketu": "Ke",
}

RAHU_KAAL = {
    0: "07:30 - 09:00", 1: "15:00 - 16:30", 2: "12:00 - 13:30",
    3: "13:30 - 15:00", 4: "10:30 - 12:00", 5: "09:00 - 10:30",
    6: "16:30 - 18:00",
}

def get_today_panchang() -> dict[str, Any]:
    now = datetime.now(timezone.utc)
    jd = swe.julday(now.year, now.month, now.day, now.hour + now.minute / 60.0)
    p = panchanga(jd)
    p["Date"] = now.strftime("%d %b %Y")
    p["Weekday"] = now.strftime("%A")
    p["RahuKaal"] = RAHU_KAAL.get(now.weekday(), "12:00 - 13:30")
    return p

def navamsa_sign_index(lon: float) -> int:
    s_idx = sign_index(lon)
    pada_in_sign = int((lon % 30.0) // (30.0 / 9.0))
    starts = {0: 0, 4: 0, 8: 0, 1: 9, 5: 9, 9: 9, 2: 6, 6: 6, 10: 6, 3: 3, 7: 3, 11: 3}
    return (starts[s_idx] + pada_in_sign) % 12

def build_d9_chart(d1_chart: dict[str, Any]) -> dict[str, Any]:
    asc_d9 = navamsa_sign_index(float(d1_chart["Ascendant"]["longitude"]))
    d9_planets = {}
    for name, p in d1_chart["Planets"].items():
        s_d9 = navamsa_sign_index(float(p["longitude"]))
        d9_planets[name] = {
            "sign": SIGNS[s_d9],
            "sign_en": SIGNS_EN[s_d9],
            "sign_index": s_d9,
            "retrograde": p.get("retrograde", False),
        }
    return {
        "Ascendant": {"sign": SIGNS[asc_d9], "sign_en": SIGNS_EN[asc_d9], "sign_index": asc_d9},
        "Planets": d9_planets,
    }

def _group_by_sign(chart: dict[str, Any], transit_planets: dict[str, Any] | None = None) -> tuple[int, dict[int, list[tuple[str, bool]]]]:
    asc_lon = chart["Ascendant"].get("longitude")
    asc_idx = sign_index(float(asc_lon)) if asc_lon is not None else int(chart["Ascendant"]["sign_index"])
    by_sign: dict[int, list[tuple[str, bool]]] = {i: [] for i in range(12)}
    by_sign[asc_idx].append(("Asc", False))
    for name, p in chart["Planets"].items():
        s_idx = sign_index(float(p["longitude"])) if "longitude" in p else int(p["sign_index"])
        lbl = SHORT_NAMES.get(name, name[:2]) + ("(R)" if p.get("retrograde") else "")
        by_sign[s_idx].append((lbl, False))
    if transit_planets:
        for name, tp in transit_planets.items():
            t_idx = int(tp.get("sign_index", 0))
            lbl = SHORT_NAMES.get(name, name[:2]) + "*"
            by_sign[t_idx].append((lbl, True))
    return asc_idx, by_sign

def render_north_indian_svg(chart: dict[str, Any], label: str = "D1", transit_planets: dict[str, Any] | None = None) -> str:
    asc_idx, by_sign = _group_by_sign(chart, transit_planets)
    centers = {
        1: (160, 72), 2: (80, 42), 3: (42, 82), 4: (85, 160),
        5: (42, 238), 6: (80, 282), 7: (160, 246), 8: (240, 282),
        9: (278, 238), 10: (235, 160), 11: (278, 82), 12: (240, 42),
    }
    items = []
    for h in range(1, 13):
        s_idx = (asc_idx + h - 1) % 12
        cx, cy = centers[h]
        items.append(f'<text x="{cx}" y="{cy - 12}" fill="#f59e0b" font-size="10" font-weight="bold" text-anchor="middle">{s_idx + 1}</text>')
        plist = by_sign[s_idx]
        for row_i in range(0, len(plist), 3):
            chunk = plist[row_i:row_i + 3]
            y_pos = cy + 2 + (row_i // 3) * 12
            spans = " ".join(
                f'<tspan fill="{"#34d399" if is_tr else "#f8fafc"}">{txt}</tspan>'
                for txt, is_tr in chunk
            )
            items.append(f'<text x="{cx}" y="{y_pos}" font-size="10.5" font-weight="600" text-anchor="middle">{spans}</text>')
    return (
        f'<svg viewBox="0 0 320 320" style="width:100%;max-width:330px;height:auto;background:#0e1424;border-radius:14px;border:1px solid #f59e0b;">'
        f'<rect x="10" y="10" width="300" height="300" fill="none" stroke="#f59e0b" stroke-width="1.8"/>'
        f'<line x1="10" y1="10" x2="310" y2="310" stroke="#334155" stroke-width="1.2"/>'
        f'<line x1="310" y1="10" x2="10" y2="310" stroke="#334155" stroke-width="1.2"/>'
        f'<polygon points="160,10 310,160 160,310 10,160" fill="none" stroke="#f59e0b" stroke-width="1.5"/>'
        f'<text x="160" y="164" fill="#fbbf24" font-size="11" font-weight="bold" text-anchor="middle">{label}</text>'
        + "".join(items) + "</svg>"
    )

def render_south_indian_svg(chart: dict[str, Any], label: str = "D1", transit_planets: dict[str, Any] | None = None) -> str:
    _, by_sign = _group_by_sign(chart, transit_planets)
    grid = {
        11: (0, 0), 0: (1, 0), 1: (2, 0), 2: (3, 0),
        10: (0, 1), 3: (3, 1), 9: (0, 2), 4: (3, 2),
        8: (0, 3), 7: (1, 3), 6: (2, 3), 5: (3, 3),
    }
    cells = []
    for s_idx, (gx, gy) in grid.items():
        x, y = 10 + gx * 75, 10 + gy * 75
        cells.append(f'<rect x="{x}" y="{y}" width="75" height="75" fill="none" stroke="#334155" stroke-width="1.2"/>')
        cells.append(f'<text x="{x + 6}" y="{y + 14}" fill="#f59e0b" font-size="9" font-weight="bold">{SIGNS_EN[s_idx][:3]}</text>')
        plist = by_sign[s_idx]
        for row_i in range(0, len(plist), 2):
            chunk = plist[row_i:row_i + 2]
            spans = " ".join(
                f'<tspan fill="{"#34d399" if is_tr else "#f8fafc"}">{txt}</tspan>'
                for txt, is_tr in chunk
            )
            cells.append(f'<text x="{x + 37}" y="{y + 30 + (row_i // 2) * 12}" font-size="10" font-weight="600" text-anchor="middle">{spans}</text>')
    return (
        f'<svg viewBox="0 0 320 320" style="width:100%;max-width:330px;height:auto;background:#0e1424;border-radius:14px;border:1px solid #f59e0b;">'
        f'<rect x="10" y="10" width="300" height="300" fill="none" stroke="#f59e0b" stroke-width="1.8"/>'
        f'<text x="160" y="164" fill="#fbbf24" font-size="13" font-weight="bold" text-anchor="middle">{label}</text>'
        + "".join(cells) + "</svg>"
    )

def build_visual_charts(d1_chart: dict[str, Any], transit_planets: dict[str, Any] | None = None) -> dict[str, Any]:
    d9 = build_d9_chart(d1_chart)
    res = {
        "d9_chart": d9,
        "d1_north_svg": render_north_indian_svg(d1_chart, "D1 Lagna"),
        "d9_north_svg": render_north_indian_svg(d9, "D9 Navamsa"),
        "d1_south_svg": render_south_indian_svg(d1_chart, "D1 Lagna"),
        "d9_south_svg": render_south_indian_svg(d9, "D9 Navamsa"),
    }
    if transit_planets:
        res["d1_north_gochar_svg"] = render_north_indian_svg(d1_chart, "D1 + Gochar*", transit_planets)
        res["d1_south_gochar_svg"] = render_south_indian_svg(d1_chart, "D1 + Gochar*", transit_planets)
    return res
