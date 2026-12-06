from __future__ import annotations
from datetime import datetime, timedelta, timezone
from typing import Any
import swisseph as swe
from .constants import NAKSHATRA_LORDS
from .ephemeris import _NAKSHATRA_SPAN, nakshatra_of, planet_positions, sign_index

DASHA_YEARS = {"Ketu": 7, "Venus": 20, "Sun": 6, "Moon": 10, "Mars": 7, "Rahu": 18, "Jupiter": 16, "Saturn": 19, "Mercury": 17}
DASHA_SEQUENCE = ["Ketu", "Venus", "Sun", "Moon", "Mars", "Rahu", "Jupiter", "Saturn", "Mercury"]
SOLAR_YEAR_DAYS = 365.2425

def _jd_to_datetime(jd: float) -> datetime:
    y, m, d, hf = swe.revjul(jd)
    h = int(hf)
    mi = int((hf - h) * 60)
    s = int((((hf - h) * 60) - mi) * 60)
    return datetime(y, m, d, h, mi, s, tzinfo=timezone.utc)

def calculate_vimshottari_dasha(birth_jd: float, moon_longitude: float) -> dict[str, Any]:
    now = datetime.now(timezone.utc)
    birth_dt = _jd_to_datetime(birth_jd)
    nak_idx, _, _ = nakshatra_of(moon_longitude)
    start_lord = NAKSHATRA_LORDS[nak_idx]
    balance_fraction = 1.0 - ((moon_longitude % _NAKSHATRA_SPAN) / _NAKSHATRA_SPAN)
    start_seq_idx = DASHA_SEQUENCE.index(start_lord)

    cursor_dt = birth_dt
    full_timeline: list[dict[str, Any]] = []
    current_md = None
    current_ad = None
    upcoming_ads: list[dict[str, str]] = []

    for offset in range(9):
        lord = DASHA_SEQUENCE[(start_seq_idx + offset) % 9]
        full_years = DASHA_YEARS[lord]
        years = full_years * (balance_fraction if offset == 0 else 1.0)
        end_dt = cursor_dt + timedelta(days=years * SOLAR_YEAR_DAYS)
        is_active_md = cursor_dt <= now <= end_dt

        md_full_days = full_years * SOLAR_YEAR_DAYS
        ad_cursor = end_dt - timedelta(days=md_full_days)
        md_seq_idx = DASHA_SEQUENCE.index(lord)
        antardashas: list[dict[str, Any]] = []

        for ad_off in range(9):
            ad_lord = DASHA_SEQUENCE[(md_seq_idx + ad_off) % 9]
            ad_end = ad_cursor + timedelta(days=md_full_days * (DASHA_YEARS[ad_lord] / 120.0))
            if ad_end > birth_dt:
                disp_start = max(ad_cursor, birth_dt)
                is_active_ad = disp_start <= now <= ad_end
                ad_entry = {
                    "lord": ad_lord,
                    "start": disp_start.strftime("%Y-%m-%d"),
                    "end": ad_end.strftime("%Y-%m-%d"),
                    "active": is_active_ad,
                }
                antardashas.append(ad_entry)
                if is_active_ad:
                    current_ad = ad_entry
                elif disp_start > now and len(upcoming_ads) < 2:
                    upcoming_ads.append(ad_entry)
            ad_cursor = ad_end

        md_entry = {
            "lord": lord,
            "start": cursor_dt.strftime("%Y-%m-%d"),
            "end": end_dt.strftime("%Y-%m-%d"),
            "years": round(years, 1),
            "active": is_active_md,
            "antardashas": antardashas,
        }
        full_timeline.append(md_entry)
        if is_active_md:
            current_md = md_entry
        cursor_dt = end_dt

    if current_md is None:
        current_md = full_timeline[-1]

    return {
        "mahadasha": {"lord": current_md["lord"], "start": current_md["start"], "end": current_md["end"]},
        "antardasha": current_ad or {"lord": current_md["lord"], "start": current_md["start"], "end": current_md["end"]},
        "upcoming_antardashas": upcoming_ads,
        "timeline": full_timeline,
    }

def calculate_live_transits(natal_asc_lon: float, natal_moon_lon: float) -> dict[str, Any]:
    now = datetime.now(timezone.utc)
    now_jd = swe.julday(now.year, now.month, now.day, now.hour + now.minute / 60.0 + now.second / 3600.0)
    transit_planets = planet_positions(now_jd)
    asc_idx = sign_index(natal_asc_lon)
    moon_idx = sign_index(natal_moon_lon)
    summary: dict[str, Any] = {}
    for name, data in transit_planets.items():
        t_idx = sign_index(data["longitude"])
        summary[name] = {
            "sign": data["sign"], "sign_index": t_idx, "longitude": data["longitude"],
            "sign_en": data["sign_en"],
            "degree": data["degree"],
            "nakshatra": data["nakshatra"],
            "retrograde": data["retrograde"],
            "house_from_lagna": (t_idx - asc_idx) % 12 + 1,
            "house_from_moon": (t_idx - moon_idx) % 12 + 1,
        }
    return {"date_utc": now.strftime("%Y-%m-%d"), "planets": summary}

