"""callbacks/upload_cb.py"""
import base64
from dash import Input, Output, html, ALL, ctx
from utils.parser import parse_and_store
from utils.db import get_conn
from utils.date_utils import get_sorted_periods


def _delete_period(period_str: str):
    parts = period_str.rsplit(" ", 1)
    if len(parts) != 2: return False
    tanggal, tahun = parts[0].strip(), parts[1].strip()
    tables = ["by_genre","by_channel","by_channel_per_genre","by_inhouse","tvn_impact"]
    conn = get_conn()
    for t in tables:
        try:
            conn.execute(f"DELETE FROM {t} WHERE tanggal=? AND tahun=?", (tanggal, tahun))
        except Exception:
            pass
    conn.commit()
    conn.close()
    return True


def _render_history():
    periods = get_sorted_periods("by_genre", ascending=False)  # newest first by real date
    if not periods:
        return html.Div("Belum ada data yang terupload.",
                        style={"fontSize":"13px","color":"#94a3b8","padding":"12px 0"})
    rows = []
    for i, p in enumerate(periods):
        rows.append(html.Div(
            style={"display":"flex","alignItems":"center","justifyContent":"space-between",
                   "padding":"10px 4px",
                   "borderBottom":"1px solid #f1f5f9" if i < len(periods)-1 else "none"},
            children=[
                html.Div([
                    html.Span("📅", style={"marginRight":"8px","fontSize":"15px"}),
                    html.Span(p, style={"fontSize":"13.5px","fontWeight":"500",
                                        "color":"#1a2744"}),
                    html.Span(" (terbaru)" if i==0 else "",
                              style={"fontSize":"11px","color":"#2563eb",
                                     "marginLeft":"8px","fontWeight":"600"}),
                ]),
                html.Div(style={"display":"flex","alignItems":"center","gap":"12px"},
                         children=[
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


def register(app):
    @app.callback(
        Output("upload-status","children"),
        Output("upload-history","children"),
        Input("upload-data","contents"),
        Input("upload-data","filename"),
        prevent_initial_call=True,
    )
    def handle_upload(contents, filename):
        if contents is None:
            return "", _render_history()
        _, b64 = contents.split(",", 1)
        file_bytes = base64.b64decode(b64)
        result = parse_and_store(file_bytes)
        if result["success"]:
            rows_info = " · ".join(f"{sh}: {cnt} rows"
                                   for sh, cnt in result["rows"].items())
            warn = html.Div(
                f"⚠️ Sebagian sheet gagal: {', '.join(result['errors'])}",
                style={"marginTop":"6px","fontSize":"12px","color":"#d97706"}
            ) if result["errors"] else ""
            status = html.Div(className="alert alert-success", children=[
                html.Strong("✅ Upload berhasil! "),
                f"Period: {result['period']} | {rows_info}", warn,
            ])
        else:
            status = html.Div(className="alert alert-error", children=[
                html.Strong("❌ Upload gagal. "), html.Br(),
                ", ".join(result["errors"]),
            ])
        return status, _render_history()

    @app.callback(
        Output("upload-history","children",allow_duplicate=True),
        Output("delete-status","children"),
        Input({"type":"delete-period-btn","index":ALL},"n_clicks"),
        prevent_initial_call=True,
    )
    def handle_delete(n_clicks_list):
        triggered = ctx.triggered_id
        if triggered is None or not any(n_clicks_list):
            return _render_history(), ""
        period_str = triggered["index"]
        success = _delete_period(period_str)
        status = html.Div(
            className="alert alert-success" if success else "alert alert-error",
            children=f"{'✅' if success else '❌'} "
                     f"{'Data' if success else 'Gagal hapus'} periode '{period_str}'"
                     f"{' berhasil dihapus.' if success else '.'}",
            style={"marginTop":"8px"},
        )
        return _render_history(), status
