"""layouts/historical.py"""
from dash import html, dcc
import plotly.graph_objects as go
from config import COLORS


def _empty_fig(msg="Belum ada data historis"):
    fig = go.Figure()
    fig.add_annotation(text=msg, xref="paper", yref="paper",
                       x=.5, y=.5, showarrow=False,
                       font=dict(size=13, color=COLORS["gray_400"]))
    fig.update_layout(plot_bgcolor="white", paper_bgcolor="white",
                      xaxis=dict(visible=False), yaxis=dict(visible=False),
                      margin=dict(l=20, r=20, t=20, b=20))
    return fig


def build_historical(
    genre_options: list = None,
    channel_options: list = None,
    fig_wh_genre=None,
    fig_wh_channel=None,
    fig_tvn=None,
) -> html.Div:

    genre_options   = genre_options   or []
    channel_options = channel_options or []

    return html.Div([
        html.Div(className="section-header", children=[
            html.H2("Historical Trend"),
            html.Div(className="section-line"),
            html.Span("2025 – sekarang", className="period-chip"),
        ]),

        # Filter bar
        html.Div(className="chart-card", style={"padding": "16px 24px",
                                                 "marginBottom": "20px"}, children=[
            html.Div(style={"display": "flex", "gap": "20px",
                            "alignItems": "center", "flexWrap": "wrap"}, children=[
                html.Div([
                    html.Label("Filter Genre", style={"fontSize": "12px",
                               "fontWeight": "600", "color": "#475569",
                               "marginBottom": "6px", "display": "block"}),
                    dcc.Dropdown(
                        id="hist-genre-filter",
                        options=genre_options,
                        value=None,
                        placeholder="Semua genre",
                        clearable=True,
                        style={"minWidth": "200px", "fontSize": "13px"},
                    ),
                ]),
                html.Div([
                    html.Label("Filter Channel", style={"fontSize": "12px",
                               "fontWeight": "600", "color": "#475569",
                               "marginBottom": "6px", "display": "block"}),
                    dcc.Dropdown(
                        id="hist-channel-filter",
                        options=channel_options,
                        value=None,
                        placeholder="Semua channel",
                        clearable=True,
                        style={"minWidth": "220px", "fontSize": "13px"},
                    ),
                ]),
            ]),
        ]),

        # Watch Hour by Genre historical
        html.Div(className="chart-card", children=[
            html.Div(className="chart-card-header", children=[
                html.Div([
                    html.Div("Watch Hour by Genre — Historis", className="chart-card-title"),
                    html.Div("Tren mingguan per genre dari 2025 hingga sekarang",
                             className="chart-card-subtitle"),
                ]),
            ]),
            dcc.Graph(
                id="hist-genre-chart",
                figure=fig_wh_genre or _empty_fig(),
                config={"displayModeBar": True,
                        "modeBarButtonsToRemove": ["lasso2d", "select2d"]},
                style={"height": "320px"},
            ),
        ]),

        # Watch Hour by Channel historical
        html.Div(className="chart-card", children=[
            html.Div(className="chart-card-header", children=[
                html.Div([
                    html.Div("Top Channel — Tren Historis", className="chart-card-title"),
                    html.Div("Watch hour 10 channel teratas dari waktu ke waktu",
                             className="chart-card-subtitle"),
                ]),
            ]),
            dcc.Graph(
                id="hist-channel-chart",
                figure=fig_wh_channel or _empty_fig(),
                config={"displayModeBar": True,
                        "modeBarButtonsToRemove": ["lasso2d", "select2d"]},
                style={"height": "320px"},
            ),
        ]),

        # TVN / Korean channels
        html.Div(className="chart-card", children=[
            html.Div(className="chart-card-header", children=[
                html.Div([
                    html.Div("Korean Channel Trend (TVN Impact)", className="chart-card-title"),
                    html.Div("Performa channel Korea dari waktu ke waktu",
                             className="chart-card-subtitle"),
                ]),
            ]),
            dcc.Graph(
                id="hist-tvn-chart",
                figure=fig_tvn or _empty_fig(),
                config={"displayModeBar": True,
                        "modeBarButtonsToRemove": ["lasso2d", "select2d"]},
                style={"height": "280px"},
            ),
        ]),
    ])
