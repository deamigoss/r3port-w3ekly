"""callbacks/genre_cb.py"""
import pandas as pd
import plotly.graph_objects as go
from dash import html, dcc, Input, Output
from utils.db import load, get_latest_period
from utils.type_fix import fix_types
from utils.date_utils import get_sorted_periods, get_latest_two_periods

PALETTE = ["#2563eb","#c026d3","#16a34a","#d97706","#dc2626",
           "#0891b2","#7c3aed","#db2777","#059669","#ea580c"]


def _bar(df):
    n = len(df)
    df = df.sort_values("watch_hour", ascending=True)
    max_wh = float(df["watch_hour"].max()) if not df.empty else 1
    fig = go.Figure(go.Bar(
        y=df["genre"], x=df["watch_hour"].apply(float), orientation="h",
        marker_color=[PALETTE[i % len(PALETTE)] for i in range(n)],
        text=df["watch_hour"].apply(lambda v: f"{float(v):,.0f}"),
        textposition="outside", textfont=dict(size=11),
    ))
    fig.update_layout(
        plot_bgcolor="white", paper_bgcolor="white",
        margin=dict(l=10, r=90, t=10, b=20),
        xaxis=dict(title="Watch Hour", tickfont=dict(size=10),
                   showgrid=True, gridcolor="#f1f5f9", automargin=True,
                   range=[0, max_wh * 1.22]),
        yaxis=dict(tickfont=dict(size=12), automargin=True),
        bargap=0.28, height=max(280, n * 44 + 60),
    )
    return fig


def _donut(df):
    fig = go.Figure(go.Pie(
        labels=df["genre"], values=df["watch_hour"].apply(float),
        hole=0.42, marker=dict(colors=PALETTE[:len(df)]),
        textinfo="percent", textfont=dict(size=11),
        hovertemplate="<b>%{label}</b><br>Watch Hour: %{value:,.0f}<br>%{percent}<extra></extra>",
    ))
    fig.update_layout(
        plot_bgcolor="white", paper_bgcolor="white",
        margin=dict(l=10, r=10, t=10, b=10),
        legend=dict(font=dict(size=10), orientation="v", x=1.02, y=0.5, xanchor="left"),
        height=max(280, len(df) * 44 + 60),
    )
    return fig


def _comparison_bar(df_curr, df_prev, tanggal_curr, tanggal_prev):
    """Side-by-side bar comparing 2 periods."""
    genres = sorted(set(df_curr["genre"].tolist()) | set(df_prev["genre"].tolist()))
    curr_vals = [float(df_curr[df_curr["genre"]==g]["watch_hour"].sum()) for g in genres]
    prev_vals = [float(df_prev[df_prev["genre"]==g]["watch_hour"].sum()) for g in genres]
    fig = go.Figure([
        go.Bar(name=tanggal_curr, x=genres, y=curr_vals,
               marker_color="#2563eb",
               text=[f"{v:,.0f}" for v in curr_vals],
               textposition="outside", textfont=dict(size=9)),
        go.Bar(name=tanggal_prev, x=genres, y=prev_vals,
               marker_color="#94a3b8",
               text=[f"{v:,.0f}" for v in prev_vals],
               textposition="outside", textfont=dict(size=9)),
    ])
    max_val = max(max(curr_vals), max(prev_vals)) if curr_vals and prev_vals else 1
    fig.update_layout(
        barmode="group",
        plot_bgcolor="white", paper_bgcolor="white",
        margin=dict(l=10, r=10, t=30, b=80),
        xaxis=dict(tickfont=dict(size=10), tickangle=-30, automargin=True),
        yaxis=dict(title="Watch Hour", tickfont=dict(size=10),
                   showgrid=True, gridcolor="#f1f5f9",
                   range=[0, max_val * 1.22]),
        legend=dict(orientation="h", y=1.12, font=dict(size=10)),
        bargap=0.2, bargroupgap=0.05,
        height=360,
    )
    return fig


def get_genre_content():
    df_all  = fix_types(load("by_genre"))
    periods = get_sorted_periods("by_genre", ascending=False)  # newest first
    tanggal, tahun = get_latest_period("by_genre")
    latest = f"{tanggal} {tahun}" if tanggal else None
    latest2, prev2 = get_latest_two_periods("by_genre")

    if df_all.empty or not latest:
        return html.Div([
            html.Div(className="section-header", children=[
                html.H2("Genre Performance"), html.Div(className="section-line")]),
            html.Div(className="alert alert-info",
                     children="Belum ada data. Upload file Excel."),
        ])

    return html.Div([
        html.Div(className="section-header", children=[
            html.H2("Genre Performance"), html.Div(className="section-line"),
            html.Span(id="genre-period-chip", className="period-chip",
                      children=f"{tanggal} {tahun}"),
        ]),
        html.Div(className="filter-bar", children=[
            html.Div(className="filter-group", children=[
                html.Label("Mode Tampilan"),
                dcc.Dropdown(id="genre-mode-filter",
                             options=[
                                 {"label":"Minggu ini vs minggu lalu","value":"compare"},
                                 {"label":"Satu periode","value":"single"},
                             ],
                             value="compare", clearable=False,
                             style={"fontSize":"12.5px","minWidth":"240px"}),
            ]),
            html.Div(className="filter-group", children=[
                html.Label("Pilih Periode"),
                dcc.Dropdown(id="genre-period-filter",
                             options=[{"label":p,"value":p} for p in periods],
                             value=latest, clearable=False,
                             style={"fontSize":"12.5px","minWidth":"200px"}),
            ]),
            html.Div(className="filter-group", children=[
                html.Label("Filter Genre"),
                dcc.Dropdown(id="genre-filter", options=[], value=None,
                             multi=True, placeholder="Semua genre",
                             style={"fontSize":"12.5px","minWidth":"200px"}),
            ]),
        ]),
        html.Div(id="genre-insight-box"),
        html.Div(id="genre-charts-area"),
    ])


def register(app):
    @app.callback(
        Output("genre-filter","options"),
        Output("genre-filter","value"),
        Input("genre-period-filter","value"),
    )
    def update_opts(period):
        df_all = fix_types(load("by_genre"))
        if df_all.empty or not period: return [], None
        p = period.rsplit(" ",1)
        df = df_all[(df_all["tanggal"]==p[0])&(df_all["tahun"]==int(p[1]))]
        return [{"label":g,"value":g} for g in sorted(df["genre"].unique())], None

    @app.callback(
        Output("genre-charts-area","children"),
        Output("genre-period-chip","children"),
        Output("genre-insight-box","children"),
        Input("genre-period-filter","value"),
        Input("genre-mode-filter","value"),
        Input("genre-filter","value"),
    )
    def update_charts(period, mode, selected):
        df_all = fix_types(load("by_genre"))
        if df_all.empty or not period:
            return html.Div(className="alert alert-info",
                            children="Pilih periode."), "—", ""

        p = period.rsplit(" ",1)
        tanggal, tahun = p[0].strip(), int(p[1])
        df = df_all[(df_all["tanggal"]==tanggal)&(df_all["tahun"]==tahun)].copy()

        if selected: df = df[df["genre"].isin(selected)]
        df["watch_hour"] = pd.to_numeric(df["watch_hour"], errors="coerce").fillna(0)
        df["share"] = df["watch_hour"] / df["watch_hour"].sum() * 100
        df = df.sort_values("watch_hour", ascending=False).reset_index(drop=True)
        h = max(280, len(df) * 44 + 60)

        # Previous period for comparison
        periods_all = get_sorted_periods("by_genre", ascending=False)
        idx = next((i for i,x in enumerate(periods_all) if x==period), None)
        prev_period = periods_all[idx+1] if idx is not None and idx+1 < len(periods_all) else None
        df_prev = pd.DataFrame()
        tanggal_prev = ""
        if prev_period:
            pp = prev_period.rsplit(" ",1)
            tanggal_prev = pp[0].strip()
            df_prev = fix_types(load("by_genre"))
            df_prev = df_prev[(df_prev["tanggal"]==tanggal_prev)&
                              (df_prev["tahun"]==int(pp[1]))].copy()
            df_prev["watch_hour"] = pd.to_numeric(df_prev["watch_hour"],errors="coerce").fillna(0)

        # Build insight
        insight_lines = []
        if not df.empty:
            top = df.iloc[0]
            insight_lines.append(
                f"🏆 Genre tertinggi: **{top['genre']}** ({float(top['watch_hour']):,.0f} jam, {float(top['share']):.1f}%)."
            )
        if not df_prev.empty and not df.empty:
            total_curr = float(df["watch_hour"].sum())
            total_prev = float(df_prev["watch_hour"].sum())
            if total_prev > 0:
                delta = (total_curr - total_prev) / total_prev * 100
                insight_lines.append(
                    f"{'📈' if delta>=0 else '📉'} Total watch hour "
                    f"{'naik' if delta>=0 else 'turun'} **{abs(delta):.1f}%** "
                    f"vs periode sebelumnya ({tanggal_prev})."
                )
        insight_block = html.Div(className="insight-box", children=[
            html.Div("💡 Insight", style={"fontWeight":"700","fontSize":"12px",
                     "color":"#1a2744","marginBottom":"8px"}),
            *[dcc.Markdown(l, style={"marginBottom":"4px","fontSize":"12.5px",
                                      "color":"#1a2744","lineHeight":"1.5"})
              for l in insight_lines],
        ]) if insight_lines else html.Div()

        # Table rows
        rows = []
        for i, row in df.iterrows():
            rows.append(html.Tr([
                html.Td(str(i+1), style={"textAlign":"center","color":"#94a3b8"}),
                html.Td(html.Span("█",style={"color":PALETTE[i%len(PALETTE)],"fontSize":"15px"}),
                        style={"textAlign":"center"}),
                html.Td(row["genre"], style={"fontWeight":"500"}),
                html.Td(f"{float(row['watch_hour']):,.1f}", style={"textAlign":"right"}),
                html.Td(html.Span(f"{float(row['share']):.2f}%",
                        style={"background":"#dbeafe","color":"#2563eb","padding":"2px 8px",
                               "borderRadius":"12px","fontWeight":"600","fontSize":"11px"}),
                        style={"textAlign":"center"}),
            ]))

        charts_content = []

        if mode == "compare" and not df_prev.empty:
            if selected: df_prev = df_prev[df_prev["genre"].isin(selected)]
            charts_content.append(html.Div(className="chart-card", children=[
                html.Div(className="chart-card-header", children=[
                    html.Div([
                        html.Div("Perbandingan: Minggu Ini vs Minggu Lalu",
                                 className="chart-card-title"),
                        html.Div(f"{tanggal} vs {tanggal_prev}",
                                 className="chart-card-subtitle"),
                    ])]),
                dcc.Graph(figure=_comparison_bar(df, df_prev, tanggal, tanggal_prev),
                          config={"displayModeBar":False},
                          style={"height":"360px"}, responsive=True),
            ]))

        charts_content.append(html.Div(className="chart-grid-2", children=[
            html.Div(className="chart-card", children=[
                html.Div(className="chart-card-header", children=[
                    html.Div([html.Div("Watch Hour by Genre", className="chart-card-title"),
                              html.Div("Total watch hours periode ini",
                                       className="chart-card-subtitle")])]),
                dcc.Graph(figure=_bar(df), config={"displayModeBar":False},
                          style={"height":f"{h}px"}, responsive=True),
            ]),
            html.Div(className="chart-card", children=[
                html.Div(className="chart-card-header", children=[
                    html.Div([html.Div("Share (%) by Genre", className="chart-card-title"),
                              html.Div("Proporsi watch hour per genre",
                                       className="chart-card-subtitle")])]),
                dcc.Graph(figure=_donut(df), config={"displayModeBar":False},
                          style={"height":f"{h}px"}, responsive=True),
            ]),
        ]))

        charts_content.append(html.Div(className="chart-card", children=[
            html.Div(className="chart-card-header", children=[
                html.Div("Detail Tabel Genre", className="chart-card-title")]),
            html.Table([
                html.Thead(html.Tr([
                    html.Th("#",style={"width":"36px","textAlign":"center"}),
                    html.Th("",style={"width":"30px"}),
                    html.Th("Genre"),
                    html.Th("Watch Hour",style={"textAlign":"right"}),
                    html.Th("Share (%)",style={"textAlign":"center"}),
                ])),
                html.Tbody(rows),
            ]),
        ]))

        return html.Div(charts_content), tanggal, insight_block
