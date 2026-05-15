"""layouts/upload.py"""
from dash import html, dcc
from utils.db import get_periods


def _render_history():
    periods = get_periods("by_genre")  # newest-first by real date
    if not periods:
        return html.Div("Belum ada data yang terupload.",
                        style={"fontSize":"13px","color":"#94a3b8","padding":"12px 0"})
    rows = []
    for i, p in enumerate(periods):
        rows.append(html.Div(
            style={
                "display":"flex","alignItems":"center",
                "justifyContent":"space-between",
                "padding":"10px 4px",
                "borderBottom":"1px solid #f1f5f9" if i < len(periods)-1 else "none",
            },
            children=[
                html.Div([
                    html.Span("📅", style={"marginRight":"8px","fontSize":"15px"}),
                    html.Span(p, style={"fontSize":"13.5px","fontWeight":"500","color":"#1a2744"}),
                    html.Span(" (terbaru)" if i == 0 else "",
                              style={"fontSize":"11px","color":"#2563eb",
                                     "marginLeft":"8px","fontWeight":"600"}),
                ]),
                html.Div(style={"display":"flex","alignItems":"center","gap":"12px"},children=[
                    html.Span("✓ Tersimpan",
                              style={"fontSize":"11px","color":"#16a34a","fontWeight":"600"}),
                    html.Button("🗑 Hapus",
                        id={"type":"delete-period-btn","index":p},
                        n_clicks=0,
                        style={"background":"none","border":"1px solid #fee2e2",
                               "color":"#dc2626","borderRadius":"6px",
                               "padding":"3px 10px","fontSize":"11px",
                               "cursor":"pointer","fontWeight":"600"}),
                ]),
            ],
        ))
    return html.Div(rows)


def build_upload() -> html.Div:
    return html.Div([
        html.Div(className="section-header", children=[
            html.H2("Upload Data Weekly"),
            html.Div(className="section-line"),
        ]),
        html.Div(className="chart-card", style={"marginBottom":"16px"}, children=[
            html.Div(className="chart-card-header", children=[
                html.Div([
                    html.Div("Cara Upload Data", className="chart-card-title"),
                    html.Div("Ikuti langkah berikut setiap minggu",
                             className="chart-card-subtitle"),
                ]),
            ]),
            html.Ol(style={"paddingLeft":"20px","fontSize":"13.5px",
                           "color":"#475569","lineHeight":"2.2"}, children=[
                html.Li("Download template Excel di bawah"),
                html.Li([html.Strong("Isi data pada 7 sheet: "),
                         "Prime Time (Ori), By Genre, By Channel, "
                         "By Channel Per Genre, By Inhouse, TVN Impact, General Overview"]),
                html.Li("Pastikan kolom Tanggal dan Tahun diisi dengan benar"),
                html.Li("Upload file Excel yang sudah diisi"),
                html.Li("Dashboard otomatis terupdate setelah upload berhasil"),
            ]),
            html.Div(style={"marginTop":"14px"}, children=[
                html.A("⬇️  Download Template Excel",
                       href="/download-template", className="btn-secondary",
                       style={"textDecoration":"none"}),
            ]),
        ]),
        html.Div(className="chart-card", children=[
            html.Div(className="chart-card-header", children=[
                html.Div([
                    html.Div("Upload File Excel", className="chart-card-title"),
                    html.Div("Format: .xlsx | 6 sheet wajib ada",
                             className="chart-card-subtitle"),
                ]),
            ]),
            dcc.Upload(
                id="upload-data",
                children=html.Div([
                    html.Span("📤", className="upload-icon"),
                    html.Div("Drag & Drop atau Klik untuk pilih file",
                             className="upload-title"),
                    html.Div("File Excel (.xlsx)", className="upload-sub"),
                ]),
                style={"border":"2px dashed #e2e8f0","borderRadius":"10px",
                       "padding":"36px","textAlign":"center","cursor":"pointer",
                       "background":"#f8fafc"},
                multiple=False, accept=".xlsx",
            ),
            html.Div(id="upload-status", style={"marginTop":"10px"}),
        ]),
        html.Div(className="chart-card", children=[
            html.Div(className="chart-card-header", children=[
                html.Div([
                    html.Div("Riwayat Upload", className="chart-card-title"),
                    html.Div("Terbaru di atas · klik 🗑 untuk hapus periode",
                             className="chart-card-subtitle"),
                ]),
            ]),
            html.Div(id="upload-history", children=_render_history()),
            html.Div(id="delete-status"),
        ]),
    ])
