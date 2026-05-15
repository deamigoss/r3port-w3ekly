"""app.py — Xstream Weekly Dashboard"""
import dash
from dash import html, dcc, Input, Output, State, ctx
import dash_bootstrap_components as dbc
import flask

from config import APP_TITLE, DEBUG, PORT, COLORS
from layouts.sidebar import build_sidebar, NAV_ITEMS
from layouts.upload import build_upload
from utils.db import init_db, get_latest_period

init_db()

app = dash.Dash(
    __name__,
    suppress_callback_exceptions=True,
    title=APP_TITLE,
    external_stylesheets=[dbc.themes.BOOTSTRAP],
    meta_tags=[{"name":"viewport","content":"width=device-width,initial-scale=1"}],
)
server = app.server


@server.route("/download-template")
def download_template():
    from config import TEMPLATE_PATH
    if TEMPLATE_PATH.exists():
        return flask.send_file(str(TEMPLATE_PATH), as_attachment=True,
            download_name="template_weekly.xlsx",
            mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
    return "Template tidak ditemukan.", 404


app.layout = html.Div([
    dcc.Store(id="current-page", data="overview"),
    html.Div(style={"display":"flex","minHeight":"100vh"}, children=[
        html.Div(id="sidebar-container", children=build_sidebar("overview")),
        html.Div(id="main-content", children=[
            html.Div(id="topbar", children=[
                html.Div(id="topbar-title", children="Overview"),
                html.Div(id="topbar-period", children=[
                    html.Span("Period:", style={"color":COLORS["gray_400"],
                                                "fontSize":"12px","marginRight":"6px"}),
                    html.Span(id="topbar-period-chip",
                              className="period-chip", children="—"),
                ]),
            ]),
            html.Div(id="page-body",
                     children=[html.Div(id="page-content")]),
        ]),
    ]),
])


@app.callback(
    Output("current-page","data"),
    Output("sidebar-container","children"),
    Output("topbar-title","children"),
    [Input({"type":"nav-btn","index":pid},"n_clicks") for pid,_,_ in NAV_ITEMS],
    State("current-page","data"),
    prevent_initial_call=True,
)
def navigate(*args):
    state = args[-1]
    triggered = ctx.triggered_id
    if not triggered: return state, build_sidebar(state), _title(state)
    page = triggered["index"]
    return page, build_sidebar(page), _title(page)


def _title(page):
    return {pid:lbl for pid,_,lbl in NAV_ITEMS}.get(page, page.capitalize())


@app.callback(
    Output("page-content","children"),
    Output("topbar-period-chip","children"),
    Input("current-page","data"),
)
def render_page(page):
    tanggal, tahun = get_latest_period("by_genre")
    period_label = f"{tanggal} {tahun}" if tanggal else "—"

    if page == "overview":
        from callbacks.overview_cb import render_overview_content
        return render_overview_content(), period_label
    elif page == "genre":
        from callbacks.genre_cb import get_genre_content
        return get_genre_content(), period_label
    elif page == "channel":
        from callbacks.channel_cb import get_channel_content
        return get_channel_content(), period_label
    elif page == "channel_per_genre":
        from callbacks.channel_per_genre_cb import get_cpg_content
        return get_cpg_content(), period_label
    elif page == "inhouse":
        from callbacks.inhouse_cb import get_inhouse_content
        return get_inhouse_content(), period_label
    elif page == "primetime":
        from callbacks.primetime_cb import get_primetime_content
        return get_primetime_content(), period_label
    elif page == "historical":
        from callbacks.historical_cb import get_historical_content
        return get_historical_content(), period_label
    elif page == "upload":
        return build_upload(), period_label
    return html.Div("Halaman tidak ditemukan."), period_label


# Register all callbacks
from callbacks import (upload_cb, genre_cb, channel_cb, channel_per_genre_cb,
                       inhouse_cb, historical_cb, primetime_cb)
upload_cb.register(app)
genre_cb.register(app)
channel_cb.register(app)
channel_per_genre_cb.register(app)
inhouse_cb.register(app)
historical_cb.register(app)
primetime_cb.register(app)

if __name__ == "__main__":
    app.run(debug=DEBUG, port=PORT, host="0.0.0.0")
