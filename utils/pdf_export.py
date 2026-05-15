"""
utils/pdf_export.py
Generates a clean branded PDF report using ReportLab.
Call: pdf_bytes = build_pdf(period, df_genre, df_channel, df_inhouse, df_tvn, df_genre_hist, df_ch_hist)
"""
from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.lib.units import cm
from reportlab.platypus import (SimpleDocTemplate, Paragraph, Spacer, Table,
                                 TableStyle, HRFlowable, PageBreak)
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.enums import TA_CENTER, TA_LEFT
import pandas as pd, io

C_NAVY  = colors.HexColor("#1a2744")
C_BLUE  = colors.HexColor("#2563eb")
C_LIGHT = colors.HexColor("#dbeafe")
C_GREEN = colors.HexColor("#16a34a")
C_RED   = colors.HexColor("#dc2626")
C_GRAY  = colors.HexColor("#6b7280")
C_WHITE = colors.white
C_STRIPE= colors.HexColor("#f8fafc")
C_BORDER= colors.HexColor("#e2e8f0")

def _s(name, **kw):
    defaults = dict(fontName="Helvetica", fontSize=10, textColor=C_GRAY)
    defaults.update(kw)
    return ParagraphStyle(name, **defaults)

def _table(headers, rows, col_widths=None, header_bg=None):
    W = 17.5 * cm
    n = len(headers)
    col_widths = col_widths or [W/n]*n
    header_bg = header_bg or C_NAVY
    h_row = [Paragraph(h, _s("th", fontName="Helvetica-Bold", fontSize=8,
                               textColor=C_WHITE)) for h in headers]
    body  = [[Paragraph(str(c), _s("td", fontSize=8, textColor=C_NAVY))
              for c in row] for row in rows]
    t = Table([h_row]+body, colWidths=col_widths, repeatRows=1)
    t.setStyle(TableStyle([
        ("BACKGROUND",  (0,0), (-1,0), header_bg),
        ("ROWBACKGROUNDS", (0,1),(-1,-1), [C_WHITE, C_STRIPE]),
        ("GRID",        (0,0), (-1,-1), 0.3, C_BORDER),
        ("VALIGN",      (0,0), (-1,-1), "MIDDLE"),
        ("TOPPADDING",  (0,0), (-1,-1), 5),
        ("BOTTOMPADDING",(0,0),(-1,-1), 5),
        ("LEFTPADDING", (0,0), (-1,-1), 7),
    ]))
    return t

def build_pdf(period, df_genre, df_channel, df_inhouse, df_tvn,
              df_genre_hist=None, df_ch_hist=None):
    buf = io.BytesIO()
    m   = 1.5*cm
    doc = SimpleDocTemplate(buf, pagesize=A4,
                            leftMargin=m, rightMargin=m,
                            topMargin=m, bottomMargin=m,
                            title=f"Xstream Weekly Report {period}")
    S = []

    # ── Cover ──────────────────────────────────────────────────────────────
    S += [
        Spacer(1, 4*cm),
        Paragraph("XSTREAM", _s("cov", fontName="Helvetica-Bold", fontSize=32,
                                 textColor=C_BLUE, alignment=TA_CENTER)),
        Paragraph("Weekly Channel Performance Analysis",
                  _s("cov2", fontSize=14, textColor=C_NAVY, alignment=TA_CENTER)),
        Spacer(1, .4*cm),
        HRFlowable(width="75%", thickness=2, color=C_BLUE, spaceAfter=12),
        Paragraph(f"Period: {period}",
                  _s("per", fontName="Helvetica-Bold", fontSize=16,
                     textColor=C_NAVY, alignment=TA_CENTER, spaceAfter=6)),
        Paragraph("Internal Transvision Use Only · All Rights Reserved",
                  _s("notice", fontSize=9, textColor=C_GRAY, alignment=TA_CENTER)),
        PageBreak(),
    ]

    def section(title):
        S.append(Paragraph(title, _s("sec", fontName="Helvetica-Bold", fontSize=13,
                                      textColor=C_NAVY, spaceBefore=14, spaceAfter=4)))
        S.append(HRFlowable(width="100%", thickness=.5, color=C_BORDER, spaceAfter=8))

    # ── 1. KPI Summary ──────────────────────────────────────────────────────
    section("1. Weekly Performance Summary")
    total_wh   = df_genre["watch_hour"].sum() if not df_genre.empty else 0
    n_channels = df_channel["channel_name"].nunique() if not df_channel.empty else 0
    top_ch     = df_channel.iloc[0]["channel_name"] if not df_channel.empty else "—"
    kpi_data = [
        ["Metric", "Value"],
        ["Total Watch Hour", f"{total_wh:,.0f}"],
        ["Active Channels",  str(n_channels)],
        ["Top Channel",      top_ch],
        ["Period",           period],
    ]
    S.append(_table(kpi_data[0], kpi_data[1:],
                    col_widths=[8*cm, 9.5*cm]))
    S.append(Spacer(1, .4*cm))

    # ── 2. Genre Performance ────────────────────────────────────────────────
    section("2. Genre Performance (Watch Hour Share)")
    if not df_genre.empty:
        df_g = df_genre.copy()
        df_g["share"] = df_g["watch_hour"] / df_g["watch_hour"].sum() * 100
        df_g = df_g.sort_values("watch_hour", ascending=False)
        rows = [[r["genre"], f"{r['watch_hour']:,.1f}", f"{r['share']:.1f}%"]
                for _, r in df_g.iterrows()]
        S.append(_table(["Genre","Watch Hour","Share (%)"], rows,
                         col_widths=[7*cm,5.5*cm,5*cm]))
    S.append(Spacer(1, .4*cm))

    # ── 3. Top 10 Channels ──────────────────────────────────────────────────
    section("3. Top 10 Channels")
    if not df_channel.empty:
        top10 = df_channel.nsmallest(10, "rank") if "rank" in df_channel.columns else df_channel.head(10)
        rows = []
        for _, r in top10.iterrows():
            wg = r.get("weekly_growth", 0)
            pct = wg*100 if abs(wg) <= 1 else wg
            rows.append([int(r.get("rank","")), r.get("channel_name",""),
                         r.get("genre",""), f"{r.get('watch_hour',0):,.1f}",
                         f"{abs(pct):.1f}%"])
        S.append(_table(["Rank","Channel","Genre","Watch Hour","W.Growth"],
                          rows, col_widths=[1.5*cm,5*cm,3.5*cm,3.5*cm,4*cm]))

    # ── 4. In-House Channels ────────────────────────────────────────────────
    S.append(Spacer(1,.4*cm))
    section("4. In-House Channel Performance")
    if not df_inhouse.empty:
        df_ih = df_inhouse.sort_values("watch_hour", ascending=False)
        rows = [[r.get("channel_name",""), r.get("genre",""),
                 int(r.get("rank","")),
                 f"{r.get('watch_hour',0):,.1f}",
                 f"{r.get('view_count',0):,.0f}" if r.get("view_count") else "—"]
                for _, r in df_ih.iterrows()]
        S.append(_table(["Channel","Genre","Rank","Watch Hour","View Count"],
                          rows, col_widths=[4.5*cm,3.5*cm,2*cm,3.5*cm,4*cm]))

    # ── Footer ──────────────────────────────────────────────────────────────
    S += [
        Spacer(1, 1*cm),
        HRFlowable(width="100%", thickness=.5, color=C_BORDER),
        Spacer(1, .2*cm),
        Paragraph(f"Xstream Weekly Report · {period} · Internal Transvision Use Only",
                  _s("ft", fontSize=7, textColor=C_GRAY, alignment=TA_CENTER)),
    ]

    doc.build(S)
    buf.seek(0)
    return buf.read()
