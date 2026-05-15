"""callbacks/historical_cb.py - proper date-sorted trend charts"""
import pandas as pd
import plotly.graph_objects as go
from dash import html, dcc, Input, Output
from utils.db import load, get_latest_period
from utils.type_fix import fix_types
from utils.date_utils import sort_df_by_period, get_sorted_periods

PALETTE = ["#2563eb","#c026d3","#16a34a","#d97706","#dc2626",
           "#0891b2","#7c3aed","#db2777","#059669","#ea580c"]
FILLS   = ["rgba(37,99,235,.08)","rgba(192,38,211,.08)","rgba(22,163,74,.08)",
           "rgba(217,119,6,.08)","rgba(220,38,38,.08)","rgba(8,145,178,.08)"]


def _trend(df, gcol, vcol, selected=None, top_n=8):
    """Build trend line chart, properly sorted by real date."""
    if df.empty: return go.Figure()
    df = fix_types(df.copy())
    # Sort by real date first
    df = sort_df_by_period(df, ascending=True)
    df["lbl"] = df["tanggal"].astype(str) + " " + df["tahun"].astype(str)

    # Top groups by total
    top_groups = (df.groupby(gcol)[vcol].sum()
                  .nlargest(top_n).index.tolist())
    show = selected if selected else top_groups

    fig = go.Figure()
    for i, g in enumerate(show):
        d = df[df[gcol] == g]
        if d.empty: continue
        fig.add_trace(go.Scatter(
            x=d["lbl"], y=d[vcol].apply(float),
            name=g, mode="lines+markers",
            line=dict(color=PALETTE[i % len(PALETTE)], width=2.2),
            marker=dict(size=5),
            fill="tozeroy", fillcolor=FILLS[i % len(FILLS)],
            hovertemplate=f"<b>{g}</b><br>%{{x}}<br>Watch Hour: %{{y:,.0f}}<extra></extra>",
        ))
    fig.update_layout(
        plot_bgcolor="white", paper_bgcolor="white",
        margin=dict(l=50, r=10, t=20, b=80),
        xaxis=dict(tickfont=dict(size=9), showgrid=False,
                   tickangle=-35, automargin=True),
        yaxis=dict(tickfont=dict(size=9), showgrid=True,
                   gridcolor="#f1f5f9", title="Watch Hour", automargin=True),
        legend=dict(orientation="h", y=1.12, x=0, font=dict(size=10)),
        hovermode="x unified", height=340,
    )
    return fig


def get_historical_content():
    df_genre   = fix_types(load("by_genre"))
    df_channel = fix_types(load("by_channel"))
    df_tvn     = fix_types(load("tvn_impact"))
    tanggal, tahun = get_latest_period("by_genre")
    period = f"{tanggal} {tahun}" if tanggal else "—"

    genre_opts   = [{"label":g,"value":g}
                    for g in sorted(df_genre["genre"].unique())] \
                    if not df_genre.empty else []
    channel_opts = [{"label":c,"value":c}
                    for c in sorted(df_channel["channel_name"].unique())] \
                    if not df_channel.empty else []
    tvn_opts     = [{"label":c,"value":c}
                    for c in sorted(df_tvn["channel"].unique())] \
                    if not df_tvn.empty else []

    # Insights
    insight_lines = []
    if not df_genre.empty:
        df_sorted = sort_df_by_period(df_genre, ascending=True)
        df_wh = df_sorted.groupby(["tanggal","tahun"])["watch_hour"].sum().reset_index()
        df_wh = sort_df_by_period(df_wh, ascending=True)
        if len(df_wh) >= 2:
            first = float(df_wh.iloc[0]["watch_hour"])
            last  = float(df_wh.iloc[-1]["watch_hour"])
            n_periods = len(df_wh)
            if first > 0:
                delta = (last - first) / first * 100
                insight_lines.append(
                    f"{'📈' if delta>=0 else '📉'} Dari **{n_periods} periode** data, "
                    f"total watch hour {'meningkat' if delta>=0 else 'menurun'} "
                    f"**{abs(delta):.1f}%** dari periode pertama ke terbaru."
                )
    if not df_tvn.empty:
        top_ch = df_tvn.groupby("channel")["watch_hour"].sum().idxmax()
        insight_lines.append(
            f"🇰🇷 Channel Korea dengan total watch hour tertinggi: **{top_ch}**."
        )

    insight_block = html.Div(className="insight-box", children=[
        html.Div("💡 Insight Historis", style={"fontWeight":"700","fontSize":"12px",
                 "color":"#1a2744","marginBottom":"8px"}),
        *[dcc.Markdown(l, style={"marginBottom":"4px","fontSize":"12.5px",
                                  "color":"#1a2744","lineHeight":"1.5"})
          for l in insight_lines],
    ]) if insight_lines else html.Div()

    return html.Div([
        html.Div(className="section-header", children=[
            html.H2("Historical Trend"), html.Div(className="section-line"),
            html.Span("Semua periode", className="period-chip"),
        ]),
        insight_block,

        # Genre trend
        html.Div(className="chart-card", children=[
            html.Div(className="chart-card-header", children=[
                html.Div([
                    html.Div("Watch Hour by Genre — Historis", className="chart-card-title"),
                    html.Div("Tren mingguan per genre dari awal dataset hingga sekarang",
                             className="chart-card-subtitle"),
                ]),
            ]),
            html.Div(style={"marginBottom":"10px"}, children=[
                dcc.Dropdown(id="hist-genre-filter", options=genre_opts, value=None,
                             multi=True, placeholder="Semua genre (default: top 8)",
                             style={"fontSize":"12.5px"}),
            ]),
            dcc.Graph(id="hist-genre-chart",
                      figure=_trend(df_genre, "genre", "watch_hour"),
                      config={"displayModeBar":True,
                              "modeBarButtonsToRemove":["lasso2d","select2d"]},
                      style={"height":"340px"}, responsive=True),
        ]),

        # Channel trend
        html.Div(className="chart-card", children=[
            html.Div(className="chart-card-header", children=[
                html.Div([
                    html.Div("Top Channel — Tren Historis", className="chart-card-title"),
                    html.Div("Watch hour channel pilihan dari waktu ke waktu",
                             className="chart-card-subtitle"),
                ]),
            ]),
            html.Div(style={"marginBottom":"10px"}, children=[
                dcc.Dropdown(id="hist-channel-filter", options=channel_opts, value=None,
                             multi=True, placeholder="Pilih channel (default: top 8)",
                             style={"fontSize":"12.5px"}),
            ]),
            dcc.Graph(id="hist-channel-chart",
                      figure=_trend(df_channel, "channel_name", "watch_hour", top_n=8),
                      config={"displayModeBar":True,
                              "modeBarButtonsToRemove":["lasso2d","select2d"]},
                      style={"height":"340px"}, responsive=True),
        ]),

        # TVN trend
        html.Div(className="chart-card", children=[
            html.Div(className="chart-card-header", children=[
                html.Div([
                    html.Div("Korean Channel Trend (TVN Impact)", className="chart-card-title"),
                    html.Div("Performa channel Korea — klik legend untuk filter",
                             className="chart-card-subtitle"),
                ]),
            ]),
            html.Div(style={"marginBottom":"10px"}, children=[
                dcc.Dropdown(id="hist-tvn-filter", options=tvn_opts, value=None,
                             multi=True, placeholder="Pilih channel Korea",
                             style={"fontSize":"12.5px"}),
            ]),
            dcc.Graph(id="hist-tvn-chart",
                      figure=_trend(df_tvn, "channel", "watch_hour", top_n=6),
                      config={"displayModeBar":True,
                              "modeBarButtonsToRemove":["lasso2d","select2d"]},
                      style={"height":"320px"}, responsive=True),
        ]),
    ])


def register(app):
    @app.callback(
        Output("hist-genre-chart","figure"),
        Input("hist-genre-filter","value"),
    )
    def upd_genre(sel):
        return _trend(fix_types(load("by_genre")), "genre", "watch_hour", sel)

    @app.callback(
        Output("hist-channel-chart","figure"),
        Input("hist-channel-filter","value"),
    )
    def upd_ch(sel):
        return _trend(fix_types(load("by_channel")),
                      "channel_name", "watch_hour", sel, top_n=8)

    @app.callback(
        Output("hist-tvn-chart","figure"),
        Input("hist-tvn-filter","value"),
    )
    def upd_tvn(sel):
        return _trend(fix_types(load("tvn_impact")),
                      "channel", "watch_hour", sel, top_n=6)
