from __future__ import annotations
from io import BytesIO
from typing import Any
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

def generate_kundli_pdf(
    chart: dict[str, Any],
    predictions: dict[str, Any],
    dasha: dict[str, Any],
    d9_chart: dict[str, Any],
    dignities: dict[str, list[str]] | None = None,
    yogas_info: dict[str, Any] | None = None,
    remedies_list: list[dict[str, Any]] | None = None,
    ai_summary: str = "",
    name: str = "",
) -> bytes:
    buf = BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=A4, rightMargin=32, leftMargin=32, topMargin=26, bottomMargin=24)
    styles = getSampleStyleSheet()
    title_style = ParagraphStyle("TitleGold", parent=styles["Title"], textColor=colors.HexColor("#b45309"), fontSize=19, spaceAfter=4)
    h2_style = ParagraphStyle("H2Dark", parent=styles["Heading2"], textColor=colors.HexColor("#0f172a"), fontSize=12, spaceBefore=10, spaceAfter=4)
    body_style = ParagraphStyle("BodyClean", parent=styles["Normal"], fontSize=9.5, leading=13)
    cell_style = ParagraphStyle("CellClean", parent=styles["Normal"], fontSize=8, leading=10.5)

    story = []
    heading = f"NakshatraAI Vedic Kundli Report - {name}" if name else "NakshatraAI Vedic Kundli Report"
    story.append(Paragraph(heading, title_style))
    asc = chart.get("Ascendant", {})
    panch = chart.get("Panchanga", {})
    story.append(Paragraph(
        f"<b>Ascendant (Lagna):</b> {asc.get('sign')} ({asc.get('sign_en')}) {asc.get('degree')}° | "
        f"<b>Tithi:</b> {panch.get('Tithi')} | <b>Nakshatra:</b> {panch.get('Nakshatra')} (Pada {panch.get('Pada')})",
        body_style,
    ))
    story.append(Spacer(1, 6))

    story.append(Paragraph("Active Vimshottari Dasha Periods", h2_style))
    md, ad = dasha.get("mahadasha", {}), dasha.get("antardasha", {})
    dasha_rows = [
        ["Period Level", "Planet Lord", "Start Date", "End Date"],
        ["Mahadasha", md.get("lord", "-"), md.get("start", "-"), md.get("end", "-")],
        ["Antardasha (Bhukti)", ad.get("lord", "-"), ad.get("start", "-"), ad.get("end", "-")],
    ]
    for nxt in dasha.get("upcoming_antardashas", []):
        dasha_rows.append(["Upcoming Antardasha", nxt.get("lord", "-"), nxt.get("start", "-"), nxt.get("end", "-")])

    t_dasha = Table(dasha_rows, colWidths=[145, 115, 130, 130])
    t_dasha.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#0f172a")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.HexColor("#fbbf24")),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, -1), 8.5),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#cbd5e1")),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f8fafc")]),
        ("PADDING", (0, 0), (-1, -1), 4.5),
    ]))
    story.append(t_dasha)

    story.append(Paragraph("Natal Planetary Positions, D9 Navamsa & Dignity", h2_style))
    p_rows = [["Planet", "D1 Sign", "Degree", "Nakshatra", "D9 Navamsa", "Dignity / Status"]]
    d9_planets = d9_chart.get("Planets", {})
    dignities = dignities or {}
    for pname in ("Sun", "Moon", "Mars", "Mercury", "Jupiter", "Venus", "Saturn", "Rahu", "Ketu"):
        pdata = chart.get("Planets", {}).get(pname, {})
        d9_sign = d9_planets.get(pname, {}).get("sign_en", "-")
        badges = list(dignities.get(pname, []))
        if pdata.get("retrograde"):
            badges.append("Rx")
        status = ", ".join(badges) if badges else "Direct"
        p_rows.append([pname, f"{pdata.get('sign')} ({pdata.get('sign_en')})", f"{pdata.get('degree')}°", f"{pdata.get('nakshatra')} (P{pdata.get('pada')})", d9_sign, status])

    t_planets = Table(p_rows, colWidths=[60, 120, 50, 110, 80, 100])
    t_planets.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#0f172a")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.HexColor("#fbbf24")),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, -1), 8.5),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#cbd5e1")),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f8fafc")]),
        ("PADDING", (0, 0), (-1, -1), 4),
    ]))
    story.append(t_planets)

    if yogas_info:
        story.append(Paragraph("Detected Yogas, Doshas & Saturn Sade Sati", h2_style))
        ss = yogas_info.get("sade_sati", {})
        story.append(Paragraph(f"<b>Saturn Sade Sati Status:</b> {ss.get('phase', 'Not Active')} - {ss.get('advice', '')}", body_style))
        for y in yogas_info.get("yogas", []):
            story.append(Paragraph(f"• <b>{y['name']} ({y['type']}):</b> {y['desc']}", body_style))

    if remedies_list:
        story.append(Paragraph("Parashari Remedies, Bija Mantras & Safe Gemstone Filter", h2_style))
        r_rows = [["Planet & Role", "Bija Mantra & Day", "Daan (Charity)", "Gemstone Verdict"]]
        for r in remedies_list:
            r_rows.append([
                Paragraph(f"<b>{r['planet']}</b><br/>({r['role']})<br/><i>{r['reason']}</i>", cell_style),
                Paragraph(f"<i>{r['mantra']}</i><br/><b>Day:</b> {r['day']} ({r['color']})", cell_style),
                Paragraph(r["charity"], cell_style),
                Paragraph(f"<b>{r['gem_name']}:</b> {r['gem_verdict']}", cell_style),
            ])
        t_rem = Table(r_rows, colWidths=[95, 145, 130, 150])
        t_rem.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#0f172a")),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.HexColor("#fbbf24")),
            ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
            ("FONTSIZE", (0, 0), (-1, 0), 8.5),
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#cbd5e1")),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f8fafc")]),
            ("PADDING", (0, 0), (-1, -1), 4.5),
        ]))
        story.append(t_rem)

    story.append(Paragraph("Cosmic Sage Personalized Horoscope Reading", h2_style))
    if ai_summary:
        for para in ai_summary.split("\n\n"):
            clean_p = para.strip().replace("\n", " ")
            if clean_p:
                story.append(Paragraph(clean_p, body_style))
                story.append(Spacer(1, 5))
    else:
        story.append(Paragraph(f"<b>Lagna Nature:</b> {predictions.get('personality', {}).get('lagna_nature', '-')}", body_style))
        story.append(Paragraph(f"<b>Career Outlook:</b> {predictions.get('career', {}).get('strength', '-')}", body_style))
        story.append(Paragraph(f"<b>Life Purpose:</b> {predictions.get('life_purpose', '-')}", body_style))

    story.append(Spacer(1, 8)); story.append(Paragraph("<i>Generated by NakshatraAI Vedic Astrology - Created by Sachleen Panesar</i>", body_style)); doc.build(story)
    return buf.getvalue()



