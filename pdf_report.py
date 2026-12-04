"""
pdf_report.py — Generates a 2-page A4 Transformer Design Sheet PDF
matching the factory design-sheet structure using pure-Python ReportLab.
"""

from datetime import datetime
from io import BytesIO
from typing import Any

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import (
    PageBreak,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

# Color palette (clean engineering navy & slate)
NAVY = colors.HexColor("#0F3460")
SLATE_BG = colors.HexColor("#F0F4F9")
LIGHT_BG = colors.HexColor("#FAFBFD")
BORDER = colors.HexColor("#CBD5E1")
WARN_BG = colors.HexColor("#FFF8E1")
WARN_BORDER = colors.HexColor("#D97706")
TEXT_DARK = colors.HexColor("#1E293B")
TEXT_MUTED = colors.HexColor("#64748B")


def _pdf_inr(amount: float) -> str:
    """Indian comma grouping using ASCII 'INR' (safe in built-in PDF fonts)."""
    n = int(round(float(amount)))
    sign = "-" if n < 0 else ""
    s = str(abs(n))
    if len(s) <= 3:
        return f"{sign}INR {s}"
    last3, rest = s[-3:], s[:-3]
    groups = []
    while len(rest) > 2:
        groups.append(rest[-2:])
        rest = rest[:-2]
    if rest:
        groups.append(rest)
    return f"{sign}INR {','.join(reversed(groups))},{last3}"


def _pdf_lakhs_crores(amount: float, short: bool = False) -> str:
    sign = "-" if amount < 0 else ""
    abs_val = abs(float(amount))
    if abs_val >= 1e7:
        val = abs_val / 1e7
        unit = "Cr" if short else ("Crore" if round(val, 2) == 1.0 else "Crores")
        return f"{sign}INR {val:.2f} {unit}"
    if abs_val >= 1e5:
        val = abs_val / 1e5
        unit = "L" if short else ("Lakh" if round(val, 2) == 1.0 else "Lakhs")
        return f"{sign}INR {val:.2f} {unit}"
    return _pdf_inr(amount)


def _section_bar(title: str, style: ParagraphStyle) -> Table:
    tbl = Table([[Paragraph(title, style)]], colWidths=[190 * mm])
    tbl.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), NAVY),
        ("LEFTPADDING", (0, 0), (-1, -1), 6),
        ("RIGHTPADDING", (0, 0), (-1, -1), 6),
        ("TOPPADDING", (0, 0), (-1, -1), 3.5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 3.5),
    ]))
    return tbl


def _kv_grid(rows: list[list[str]], col_widths: list[float]) -> Table:
    tbl = Table(rows, colWidths=col_widths)
    style_cmds = [
        ("FONTNAME", (0, 0), (-1, -1), "Helvetica"),
        ("FONTSIZE", (0, 0), (-1, -1), 7.6),
        ("TEXTCOLOR", (0, 0), (-1, -1), TEXT_DARK),
        ("GRID", (0, 0), (-1, -1), 0.4, BORDER),
        ("LEFTPADDING", (0, 0), (-1, -1), 4),
        ("RIGHTPADDING", (0, 0), (-1, -1), 4),
        ("TOPPADDING", (0, 0), (-1, -1), 2.8),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 2.8),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
    ]
    # Shade label columns (even indices)
    n_cols = len(col_widths)
    for c in range(0, n_cols, 2):
        style_cmds.append(("BACKGROUND", (c, 0), (c, -1), SLATE_BG))
        style_cmds.append(("FONTNAME", (c, 0), (c, -1), "Helvetica-Bold"))
        style_cmds.append(("TEXTCOLOR", (c, 0), (c, -1), NAVY))
    tbl.setStyle(TableStyle(style_cmds))
    return tbl


def build_design_sheet_pdf(
    spec: dict[str, Any],
    hybrid: dict[str, float],
    mlp: dict[str, float],
    meta: dict[str, Any],
    warnings_out: list[str],
    project_info: dict[str, str],
) -> bytes:
    """Builds the 2-page A4 Transformer Design Sheet PDF and returns raw bytes."""
    buf = BytesIO()
    doc = SimpleDocTemplate(
        buf,
        pagesize=A4,
        leftMargin=10 * mm,
        rightMargin=10 * mm,
        topMargin=10 * mm,
        bottomMargin=10 * mm,
        title=f"Transformer Design Sheet - {spec['Rating']:g} kVA",
    )

    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        "TitleBar",
        parent=styles["Normal"],
        fontName="Helvetica-Bold",
        fontSize=12,
        leading=15,
        textColor=colors.white,
    )
    subtitle_style = ParagraphStyle(
        "SubBar",
        parent=styles["Normal"],
        fontName="Helvetica",
        fontSize=8,
        leading=11,
        textColor=colors.HexColor("#DCE8F8"),
    )
    sec_style = ParagraphStyle(
        "SecBar",
        parent=styles["Normal"],
        fontName="Helvetica-Bold",
        fontSize=8.5,
        leading=10.5,
        textColor=colors.white,
    )
    small_style = ParagraphStyle(
        "Small",
        parent=styles["Normal"],
        fontName="Helvetica",
        fontSize=7.2,
        leading=9.5,
        textColor=TEXT_MUTED,
    )
    warn_style = ParagraphStyle(
        "Warn",
        parent=styles["Normal"],
        fontName="Helvetica",
        fontSize=7.3,
        leading=9.8,
        textColor=colors.HexColor("#7C2D12"),
    )

    customer = project_info.get("customer") or "Standard Customer"
    work_order = project_info.get("work_order") or "DRAFT-EST"
    designed_by = project_info.get("designed_by") or "Optimus Prime AI (v4.2)"
    company_name = project_info.get("company_name") or "TRANSFORMER DESIGN SHEET"
    date_str = datetime.now().strftime("%d-%m-%Y")

    rating_kva = float(spec["Rating"])
    hv_v = float(spec["HV_Line_Voltage"])
    lv_v = float(spec["LV_Line_Voltage"])
    hv_kv = hv_v / 1000.0
    lv_kv = lv_v / 1000.0
    cond_mat = str(spec["Conductor_Material"])
    core_grade = str(spec["Core_Grade"])
    cooling = str(spec["Cooling_Type"])

    total_cost = float(hybrid["Total_Cost"])
    mlp_cost = float(mlp["Total_Cost"])

    story = []

    # =========================================================================
    # PAGE 1 — FULL TRANSFORMER DESIGN SHEET
    # =========================================================================

    # Top Title Banner
    banner_left = Paragraph(
        f"{company_name}<br/>"
        f"<font size='8.5'>{rating_kva:g} kVA, {hv_kv:g}/{lv_kv:g} kV, 3-Phase, "
        f"{spec['Vector_Group']}, {cooling} ({cond_mat} / {core_grade})</font>",
        title_style,
    )
    banner_right = Paragraph(
        f"<b>Estimated Total Cost</b><br/>"
        f"<font size='11'><b>{_pdf_inr(total_cost)}</b></font><br/>"
        f"<font size='8'>{_pdf_lakhs_crores(total_cost, False)} | {meta.get('cost_source', 'XGB 100%')}</font>",
        subtitle_style,
    )
    banner_tbl = Table([[banner_left, banner_right]], colWidths=[122 * mm, 68 * mm])
    banner_tbl.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), NAVY),
        ("ALIGN", (1, 0), (1, 0), "RIGHT"),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("LEFTPADDING", (0, 0), (-1, -1), 8),
        ("RIGHTPADDING", (0, 0), (-1, -1), 8),
        ("TOPPADDING", (0, 0), (-1, -1), 7),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 7),
    ]))
    story.append(banner_tbl)
    story.append(Spacer(1, 3.5 * mm))

    # 1. Project Header Row
    story.append(_kv_grid(
        [
            ["Customer", customer, "Work Order", work_order, "Ref. Temp", "75 deg C", "Date", date_str],
            ["Rating (kVA)", f"{rating_kva:g}", "Volt Ratio", f"{hv_v:g}/{lv_v:g} V", "Standard BIL", f"{spec['Standard_BIL']:g} kV", "Capitalisation", "Yes (1)" if int(spec["Capitalization"]) == 1 else "No (0)"],
        ],
        [24 * mm, 24 * mm, 24 * mm, 24 * mm, 24 * mm, 23 * mm, 24 * mm, 23 * mm],
    ))
    story.append(Spacer(1, 3 * mm))

    # 2. Electrical Specification
    story.append(_section_bar("1. ELECTRICAL SPECIFICATION & GUARANTEED RATINGS", sec_style))
    story.append(_kv_grid(
        [
            ["HV Line Volts", f"{hv_v:,.0f} V", "Cooling Type", cooling, "HV Conn. Type", meta["hv_conn"]],
            ["LV Line Volts", f"{lv_v:,.0f} V", "Frequency", f"{spec['Frequency']:g} Hz", "LV Conn. Type", meta["lv_conn"]],
            ["Vector Group", str(spec["Vector_Group"]), "% Impedance", f"{spec['Target_Pct_Impedance']:g} %", "Conductor (LV/HV)", f"{cond_mat} / {cond_mat}"],
            ["Core Grade", core_grade, "Bmax Limit", f"{spec['Max_Flux_Density_max']:.3f} T", "Volts / Turn", f"{meta['volts_per_turn']:.3f} V"],
            ["HV Current (Ph/Ln)", f"{meta['hv_phase_current_a']:.2f} / {meta['hv_line_current_a']:.2f} A",
             "LV Current (Ph/Ln)", f"{meta['lv_phase_current_a']:.2f} / {meta['lv_line_current_a']:.2f} A",
             "Model Version", "Hybrid MLP+XGB v4.2"],
        ],
        [32 * mm, 31 * mm, 32 * mm, 31 * mm, 33 * mm, 31 * mm],
    ))
    story.append(Spacer(1, 3 * mm))

    # 3. Core, Winding & Clearance Design Parameters (Predicted + Derived)
    story.append(_section_bar("2. CORE, WINDING & CLEARANCE DESIGN PARAMETERS", sec_style))
    story.append(_kv_grid(
        [
            ["Core Width (SW)", f"{hybrid['Core_Width']:.3f} mm",
             "LV Turns (Derived)", f"{hybrid['LV_Turns']:.2f} (Rnd: {meta['lv_turns_rounded']})",
             "HV Turns (Derived)", f"{meta['hv_turns_derived']} turns"],
            ["Flux Density (Oper.)", f"{hybrid['Flux_Density']:.4f} T",
             "LV Width / Dia", f"{hybrid['LV_Width_Dia']:.3f} mm",
             "HV Width / Dia", f"{hybrid['HV_Width_Dia']:.3f} mm"],
            ["Core Area (Net)", f"{meta['core_area_cm2']:.2f} cm2 ({meta['core_area_mm2']:,.0f} mm2)",
             "LV Thickness", f"{hybrid['LV_Thickness']:.3f} mm",
             "LV to HV Gap", f"{hybrid['LV_to_HV_Gap']:.3f} mm"],
            ["Core Stacking Factor", f"{meta['stacking_factor']:.2f}",
             "LV Cond. Area (WxT)", f"{meta['lv_conductor_area_mm2']:.2f} mm2",
             "LV Edge Strip", f"{hybrid['LV_Edge_Strip']:.3f} mm"],
            ["Core Area Bounds", f"{spec['Core_Area_min']:,.0f} - {spec['Core_Area_max']:,.0f} mm2",
             "LV Current Density", f"{meta['lv_current_density_a_mm2']:.2f} A/mm2",
             "Window H / W Bounds", f"H:{spec['Window_Height_min']:g}-{spec['Window_Height_max']:g} | W:{spec['Window_Width_min']:g}-{spec['Window_Width_max']:g} mm"],
        ],
        [34 * mm, 29 * mm, 34 * mm, 29 * mm, 35 * mm, 29 * mm],
    ))
    story.append(Spacer(1, 3 * mm))

    # 4. Losses & Performance
    story.append(_section_bar("3. LOSSES & ELECTRICAL PERFORMANCE", sec_style))
    story.append(_kv_grid(
        [
            ["No-Load Loss (NLL)", f"{spec['No_Load_Loss']:,.2f} W",
             "100% Total Losses", f"{meta['total_loss_100_w']:,.2f} W",
             "Efficiency (100% Load)", f"{meta['efficiency_100_pct']:.3f} %"],
            ["Load Loss (LL)", f"{spec['Load_Loss']:,.2f} W",
             "50% Total Losses", f"{meta['total_loss_50_w']:,.2f} W",
             "Target Impedance", f"{spec['Target_Pct_Impedance']:g} %"],
        ],
        [35 * mm, 28 * mm, 35 * mm, 28 * mm, 35 * mm, 29 * mm],
    ))
    story.append(Spacer(1, 3 * mm))

    # 5. Material Rates & Cost Summary
    story.append(_section_bar("4. INPUT MATERIAL RATES & COST ESTIMATION SUMMARY", sec_style))
    bom_rows = [
        ["Material / Cost Component", "Unit", "Input Rate", "Model Reference / Notes"],
        ["Core Steel (AMTSA1 / CRGO)", "INR / kg", f"{spec['AMTSA1']:,.2f}", f"Grade: {core_grade}"],
        ["LV Conductor Copper (SE)", "INR / kg", f"{spec['LV_Strip_Cu_SE']:,.2f}", f"Active Cond.: {cond_mat}"],
        ["LV Conductor Aluminium (SE)", "INR / kg", f"{spec['LV_Strip_Al_SE']:,.2f}", "Runtime input / derived"],
        ["HV Conductor Copper (SE)", "INR / kg", f"{spec['HV_Wire_Cu_SE']:,.2f}", "HV winding rate"],
        ["Transformer Oil", "INR / litre", f"{spec['Oil_Cost']:,.2f}", f"Cooling: {cooling}"],
        ["MS Tank Steel", "INR / kg", f"{spec['MS_Cost']:,.2f}", "Tank & structure"],
        ["PS Radiator Panel", "INR / unit", f"{spec['PS_Radiator_Cost']:,.2f}", "Radiator bank rate"],
        ["Insulation Paper", "INR / kg", f"{spec['Insulation_Cost']:,.2f}", f"BIL: {spec['Standard_BIL']:g} kV"],
        ["Other Materials / Sundries", "INR", f"{spec['Other_Material_Cost']:,.2f}", "Fittings & accessories"],
        ["MLP Pre-Correction Cost", "INR", _pdf_inr(mlp_cost), _pdf_lakhs_crores(mlp_cost, False)],
        ["PREDICTED TOTAL COST (HYBRID)", "INR", _pdf_inr(total_cost), f"{_pdf_lakhs_crores(total_cost, False)} ({meta.get('cost_source', 'XGB 100%')})"],
    ]
    bom_tbl = Table(bom_rows, colWidths=[62 * mm, 28 * mm, 42 * mm, 58 * mm])
    bom_tbl.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), SLATE_BG),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("TEXTCOLOR", (0, 0), (-1, 0), NAVY),
        ("FONTNAME", (0, 1), (-1, -2), "Helvetica"),
        ("FONTSIZE", (0, 0), (-1, -1), 7.6),
        ("ALIGN", (2, 0), (2, -1), "RIGHT"),
        ("GRID", (0, 0), (-1, -1), 0.4, BORDER),
        ("ROWBACKGROUNDS", (0, 1), (-1, -3), [colors.white, LIGHT_BG]),
        ("BACKGROUND", (0, -1), (-1, -1), NAVY),
        ("TEXTCOLOR", (0, -1), (-1, -1), colors.white),
        ("FONTNAME", (0, -1), (-1, -1), "Helvetica-Bold"),
        ("FONTSIZE", (0, -1), (-1, -1), 8.2),
        ("LEFTPADDING", (0, 0), (-1, -1), 5),
        ("RIGHTPADDING", (0, 0), (-1, -1), 5),
        ("TOPPADDING", (0, 0), (-1, -1), 2.8),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 2.8),
    ]))
    story.append(bom_tbl)

    # Diagnostic warnings box if any
    if warnings_out:
        story.append(Spacer(1, 3 * mm))
        warn_html = "<b>DIAGNOSTIC WARNINGS (Review Before Manufacturing / Quoting):</b><br/>" + "<br/>".join(
            f"&bull; {w}" for w in warnings_out
        )
        w_tbl = Table([[Paragraph(warn_html, warn_style)]], colWidths=[190 * mm])
        w_tbl.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, -1), WARN_BG),
            ("BOX", (0, 0), (-1, -1), 0.7, WARN_BORDER),
            ("LEFTPADDING", (0, 0), (-1, -1), 6),
            ("RIGHTPADDING", (0, 0), (-1, -1), 6),
            ("TOPPADDING", (0, 0), (-1, -1), 4),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
        ]))
        story.append(w_tbl)

    story.append(Spacer(1, 5 * mm))
    sign_tbl = Table(
        [[f"Designed by: {designed_by}", "Checked by: ____________________", "Approved by: ____________________"]],
        colWidths=[64 * mm, 63 * mm, 63 * mm],
    )
    sign_tbl.setStyle(TableStyle([
        ("FONTNAME", (0, 0), (-1, -1), "Helvetica"),
        ("FONTSIZE", (0, 0), (-1, -1), 7.8),
        ("TEXTCOLOR", (0, 0), (-1, -1), TEXT_DARK),
        ("TOPPADDING", (0, 0), (-1, -1), 4),
        ("LINEABOVE", (0, 0), (-1, 0), 0.5, BORDER),
    ]))
    story.append(sign_tbl)
    story.append(Spacer(1, 2 * mm))
    story.append(Paragraph("Page 1 / 2  |  Generated by Optimus Prime Hybrid MLP+XGBoost v4.2", small_style))

    # =========================================================================
    # PAGE 2 — DESIGN ITERATION & SUMMARY TABLE (MIRRORS PAGE 2 OF REFERENCE PDF)
    # =========================================================================
    story.append(PageBreak())

    story.append(_section_bar("DESIGN SUMMARY & SPECIFICATION RECORD", sec_style))
    story.append(Spacer(1, 2 * mm))
    story.append(_kv_grid(
        [
            ["Customer", customer, "Work Order", work_order, "Date", date_str],
            ["Rating", f"{rating_kva:g} kVA", "Voltage", f"{hv_v:g}/{lv_v:g} V", "Frequency", f"{spec['Frequency']:g} Hz"],
            ["Vector Group", str(spec["Vector_Group"]), "Cooling", cooling, "Impedance", f"{spec['Target_Pct_Impedance']:g} %"],
            ["Core Grade", core_grade, "Cond. Material", f"{cond_mat}/{cond_mat}", "Impulse BIL", f"{spec['Standard_BIL']:g} kV"],
            ["Core Width", f"{hybrid['Core_Width']:.3f} mm", "Flux Density", f"{hybrid['Flux_Density']:.4f} T", "LV Turns", f"{hybrid['LV_Turns']:.2f} ({meta['lv_turns_rounded']})"],
            ["LV Width/Dia", f"{hybrid['LV_Width_Dia']:.3f} mm", "LV Thickness", f"{hybrid['LV_Thickness']:.3f} mm", "HV Width/Dia", f"{hybrid['HV_Width_Dia']:.3f} mm"],
            ["LV to HV Gap", f"{hybrid['LV_to_HV_Gap']:.3f} mm", "LV Edge Strip", f"{hybrid['LV_Edge_Strip']:.3f} mm", "Valid Designs", "1 (Hybrid v4.2)"],
        ],
        [32 * mm, 31 * mm, 32 * mm, 31 * mm, 33 * mm, 31 * mm],
    ))
    story.append(Spacer(1, 5 * mm))

    story.append(_section_bar("OPTIMISED DESIGN OUTPUT TABLE", sec_style))
    summary_headers = [
        "Sno", "Flux\n(T)", "Core W\n(mm)", "LV\nTurns", "LV Wd\n(mm)", "LV Thk\n(mm)",
        "HV Dia\n(mm)", "LV-HV\n(mm)", "LV Edge\n(mm)", "NLL\n(W)", "LL\n(W)", "%Z", "Price\n(INR)"
    ]
    summary_row = [
        "1",
        f"{hybrid['Flux_Density']:.3f}",
        f"{hybrid['Core_Width']:.2f}",
        f"{meta['lv_turns_rounded']}",
        f"{hybrid['LV_Width_Dia']:.2f}",
        f"{hybrid['LV_Thickness']:.2f}",
        f"{hybrid['HV_Width_Dia']:.2f}",
        f"{hybrid['LV_to_HV_Gap']:.2f}",
        f"{hybrid['LV_Edge_Strip']:.2f}",
        f"{spec['No_Load_Loss']:.1f}",
        f"{spec['Load_Loss']:.1f}",
        f"{spec['Target_Pct_Impedance']:.2f}",
        _pdf_inr(total_cost).replace("INR ", ""),
    ]
    sum_widths = [
        8 * mm, 13 * mm, 15 * mm, 13 * mm, 13 * mm, 13 * mm,
        13 * mm, 15 * mm, 14 * mm, 15 * mm, 16 * mm, 11 * mm, 31 * mm,
    ]
    sum_tbl = Table([summary_headers, summary_row], colWidths=sum_widths)
    sum_tbl.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), SLATE_BG),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("TEXTCOLOR", (0, 0), (-1, 0), NAVY),
        ("FONTNAME", (0, 1), (-1, 1), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, -1), 7.2),
        ("ALIGN", (0, 0), (-1, -1), "CENTER"),
        ("ALIGN", (-1, 1), (-1, 1), "RIGHT"),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("GRID", (0, 0), (-1, -1), 0.5, BORDER),
        ("TOPPADDING", (0, 0), (-1, -1), 4),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
    ]))
    story.append(sum_tbl)
    story.append(Spacer(1, 5 * mm))

    # Hybrid vs MLP Comparison Table on Page 2 for engineering review
    story.append(_section_bar("HYBRID (FINAL) VS. MLP PRE-CORRECTION COMPARISON", sec_style))
    comp_rows = [["Parameter", "Unit", "Hybrid (Final)", "MLP Only", "Delta"]]
    for label, key, unit in [
        ("Total Cost", "INR", "INR"),
        ("Core Width", "Core_Width", "mm"),
        ("Flux Density", "Flux_Density", "T"),
        ("LV Turns (Derived)", "LV_Turns", "turns"),
        ("LV Width / Dia", "LV_Width_Dia", "mm"),
        ("LV Thickness", "LV_Thickness", "mm"),
        ("HV Width / Dia", "HV_Width_Dia", "mm"),
        ("LV to HV Gap", "LV_to_HV_Gap", "mm"),
        ("LV Edge Strip", "LV_Edge_Strip", "mm"),
    ]:
        if label == "Total Cost":
            delta_pct = (total_cost - mlp_cost) / max(mlp_cost, 1.0) * 100.0
            comp_rows.append([
                label, unit,
                f"{_pdf_inr(total_cost)} ({_pdf_lakhs_crores(total_cost, True)})",
                f"{_pdf_inr(mlp_cost)} ({_pdf_lakhs_crores(mlp_cost, True)})",
                f"{delta_pct:+.1f}%",
            ])
        else:
            h_v, m_v = float(hybrid[key]), float(mlp[key])
            d_v = h_v - m_v
            d_pct = (d_v / abs(m_v) * 100.0) if m_v != 0 else 0.0
            comp_rows.append([label, unit, f"{h_v:.3f}", f"{m_v:.3f}", f"{d_v:+.2f} ({d_pct:+.1f}%)"])

    comp_tbl = Table(comp_rows, colWidths=[48 * mm, 18 * mm, 46 * mm, 46 * mm, 32 * mm])
    comp_tbl.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), SLATE_BG),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("TEXTCOLOR", (0, 0), (-1, 0), NAVY),
        ("FONTNAME", (0, 1), (-1, -1), "Helvetica"),
        ("FONTSIZE", (0, 0), (-1, -1), 7.6),
        ("ALIGN", (2, 0), (-1, -1), "RIGHT"),
        ("GRID", (0, 0), (-1, -1), 0.4, BORDER),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, LIGHT_BG]),
        ("LEFTPADDING", (0, 0), (-1, -1), 5),
        ("RIGHTPADDING", (0, 0), (-1, -1), 5),
        ("TOPPADDING", (0, 0), (-1, -1), 3),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
    ]))
    story.append(comp_tbl)
    story.append(Spacer(1, 6 * mm))

    story.append(Paragraph(
        "Note: Core Width, Flux Density, LV/HV conductor dimensions, clearances, and Total Cost are predicted by the "
        "v4.2 Hybrid MLP+XGBoost model (5:1 asymmetric cost loss). LV/HV Turns, currents, volts/turn, net core area, "
        "and full-load efficiency are derived from standard transformer physics. Verify all mechanical clearances and "
        "short-circuit thermal limits prior to shop-floor release.",
        small_style,
    ))
    story.append(Spacer(1, 4 * mm))
    story.append(Paragraph("Page 2 / 2  |  Generated by Optimus Prime Hybrid MLP+XGBoost v4.2", small_style))

    doc.build(story)
    return buf.getvalue()