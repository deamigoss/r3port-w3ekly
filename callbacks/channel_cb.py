"""callbacks/channel_cb.py - weekly growth auto-calculated when missing"""
import pandas as pd
import plotly.graph_objects as go
from dash import html, dcc, Input, Output
from utils.db import load, get_latest_period
from utils.type_fix import fix_types
from utils.date_utils import get_sorted_periods
from config import BOTTOM_N_CHANNELS

PALETTE = ["#2563eb","#c026d3","#16a34a","#d97706","#dc2626",
           "#0891b2","#7c3aed","#db2777","#059669","#ea580c"]


def _calc_weekly_growth(df_curr, df_prev):
    """Calculate weekly growth from previous period if not already in data."""
    if df_prev.empty:
        return df_curr
    df = df_curr.copy()
    # Build lookup from prev period
    prev_lookup = df_prev.set_index(
        df_prev["channel_name"].str.lower().str.strip()
    )["watch_hour"].to_dict()

    def calc_growth(row):
        # If already has valid weekly_growth, use it
        wg = row.get("weekly_growth")
        if pd.notna(wg) and wg != 0:
            return wg
        # Calculate from prev period
        key = str(row["channel_name"]).lower().strip()
        prev_wh = prev_lookup.get(key)
        if prev_wh and float(prev_wh) > 0:
            return (float(row["watch_hour"]) - float(prev_wh)) / float(prev_wh)
        return None

    df["weekly_growth"] = df.apply(calc_growth, axis=1)
    return df


def _badge(val):
    if val is None or (isinstance(val,float) and pd.isna(val)):
        return html.Span("—", style={"color":"#94a3b8"})
    v = float(val)*100 if abs(float(val))<=1 else float(val)
    c  = "#16a34a" if v>=0 else "#dc2626"
    bg = "#dcfce7" if v>=0 else "#fee2e2"
    return html.Span(f"{'▲' if v>=0 else '▼'} {abs(v):.1f}%",
                     style={"background":bg,"color":c,"padding":"2px 7px",
                            "borderRadius":"12px","fontSize":"11px","fontWeight":"600"})


def _channel_table(df):
    rows = []
    for i,(_, r) in enumerate(df.iterrows()):
        sp = r.get("share_pct",0)
        try: sp_d = f"{float(sp)*100:.2f}%" if float(sp)<1 else f"{float(sp):.2f}%"
        except: sp_d = "—"
        try: rnk = str(int(float(r.get("rank","0")))) if r.get("rank") else "—"
        except: rnk = "—"
        rows.append(html.Tr(style={"background":"#f8fafc" if i%2==0 else "#fff"},children=[
            html.Td(rnk, style={"textAlign":"center","color":"#94a3b8"}),
            html.Td(r.get("channel_name",""), style={"fontWeight":"500"}),
            html.Td(r.get("genre",""), style={"color":"#475569"}),
            html.Td(f"{float(r.get('watch_hour',0)):,.1f}", style={"textAlign":"right"}),
            html.Td(sp_d, style={"textAlign":"center"}),
            html.Td(_badge(r.get("weekly_growth")), style={"textAlign":"center"}),
        ]))
    return html.Table([
        html.Thead(html.Tr([
            html.Th(h, style={"textAlign":"center" if h not in ["Channel","Genre"] else "left"})
            for h in ["Rank","Channel","Genre","Watch Hour","Share","W.Growth"]
        ])),
        html.Tbody(rows),
    ])


def _bar_chart(df_top, title):
    df_bar = df_top.head(10).sort_values("watch_hour", ascending=True)
    max_wh = float(df_bar["watch_hour"].max()) if not df_bar.empty else 1
    fig = go.Figure(go.Bar(
        y=df_bar["channel_name"], x=df_bar["watch_hour"].apply(float),
        orientation="h",
        marker_color=[PALETTE[i%len(PALETTE)] for i in range(len(df_bar))],
        text=df_bar["watch_hour"].apply(lambda v: f"{float(v):,.0f}"),
        textposition="outside", textfont=dict(size=11),
    ))
    fig.update_layout(
        plot_bgcolor="white", paper_bgcolor="white",
        margin=dict(l=10, r=90, t=10, b=20),
        xaxis=dict(showgrid=True, gridcolor="#f1f5f9", automargin=True,
                   tickfont=dict(size=10), range=[0, max_wh*1.22]),
        yaxis=dict(tickfont=dict(size=11), automargin=True),
        bargap=0.28, height=max(280, len(df_bar)*40+60),
    )
    return fig


def _compare_bar(df_curr, df_prev, top_n, tanggal_curr, tanggal_prev):
    top_names = df_curr.nsmallest(top_n,"rank")["channel_name"].tolist() \
                if "rank" in df_curr.columns else df_curr.head(top_n)["channel_name"].tolist()
    curr_vals = [float(df_curr[df_curr["channel_name"]==n]["watch_hour"].sum()) for n in top_names]
    prev_vals = [float(df_prev[df_prev["channel_name"]==n]["watch_hour"].sum())
                 if not df_prev.empty else 0 for n in top_names]
    max_val = max(max(curr_vals or [1]), max(prev_vals or [1]))
    fig = go.Figure([
        go.Bar(name=tanggal_curr, x=top_names, y=curr_vals, marker_color="#2563eb",
               text=[f"{v:,.0f}" for v in curr_vals], textposition="outside",
               textfont=dict(size=9)),
        go.Bar(name=tanggal_prev, x=top_names, y=prev_vals, marker_color="#94a3b8",
               text=[f"{v:,.0f}" for v in prev_vals], textposition="outside",
               textfont=dict(size=9)),
    ])
    fig.update_layout(
        barmode="group", plot_bgcolor="white", paper_bgcolor="white",
        margin=dict(l=10, r=10, t=30, b=90),
        xaxis=dict(tickfont=dict(size=9), tickangle=-35, automargin=True),
        yaxis=dict(title="Watch Hour", tickfont=dict(size=10),
                   showgrid=True, gridcolor="#f1f5f9", range=[0, max_val*1.22]),
        legend=dict(orientation="h", y=1.12, font=dict(size=10)),
        height=360,
    )
    return fig


def get_channel_content():
    df_all  = fix_types(load("by_channel"))
    periods = get_sorted_periods("by_channel", ascending=False)
    tanggal, tahun = get_latest_period("by_channel")
    latest = f"{tanggal} {tahun}" if tanggal else None
    if df_all.empty or not latest:
        return html.Div([
            html.Div(className="section-header", children=[
                html.H2("Top & Bottom Channel"), html.Div(className="section-line")]),
            html.Div(className="alert alert-info", children="Belum ada data."),
        ])
    genre_opts = [{"label":g,"value":g} for g in sorted(df_all["genre"].dropna().unique())]
    return html.Div([
        html.Div(className="section-header", children=[
            html.H2("Top & Bottom Channel"), html.Div(className="section-line"),
            html.Span(id="ch-period-chip", className="period-chip",
                      children=f"{tanggal} {tahun}"),
        ]),
        html.Div(className="filter-bar", children=[
            html.Div(className="filter-group", children=[
                html.Label("Mode Tampilan"),
                dcc.Dropdown(id="ch-mode-filter",
                             options=[{"label":"Minggu ini vs minggu lalu","value":"compare"},
                                      {"label":"Satu periode","value":"single"}],
                             value="compare", clearable=False,
                             style={"fontSize":"12.5px","minWidth":"240px"}),
            ]),
            html.Div(className="filter-group", children=[
                html.Label("Pilih Periode"),
                dcc.Dropdown(id="ch-period-filter",
                             options=[{"label":p,"value":p} for p in periods],
                             value=latest, clearable=False,
                             style={"fontSize":"12.5px","minWidth":"200px"}),
            ]),
            html.Div(className="filter-group", children=[
                html.Label("Filter Genre"),
                dcc.Dropdown(id="ch-genre-filter", options=genre_opts, value=None,
                             multi=True, placeholder="Semua genre",
                             style={"fontSize":"12.5px","minWidth":"180px"}),
            ]),
            html.Div(className="filter-group", children=[
                html.Label("Top N"),
                dcc.Dropdown(id="ch-topn-filter",
                             options=[{"label":f"Top {n}","value":n} for n in [5,10,15,20]],
                             value=10, clearable=False,
                             style={"fontSize":"12.5px","minWidth":"100px"}),
            ]),
        ]),
        html.Div(id="ch-insight-box"),
        html.Div(id="channel-charts-area"),
    ])


def register(app):
    @app.callback(
        Output("channel-charts-area","children"),
        Output("ch-period-chip","children"),
        Output("ch-insight-box","children"),
        Input("ch-period-filter","value"),
        Input("ch-mode-filter","value"),
        Input("ch-genre-filter","value"),
        Input("ch-topn-filter","value"),
    )
    def update(period, mode, genres, top_n):
        df_all = fix_types(load("by_channel"))
        if df_all.empty or not period:
            return html.Div(className="alert alert-info",
                            children="Pilih periode."), "—", ""
        p = period.rsplit(" ",1)
        tanggal, tahun = p[0].strip(), int(p[1])
        df = df_all[(df_all["tanggal"]==tanggal)&(df_all["tahun"]==tahun)].copy()
        if genres: df = df[df["genre"].isin(genres)]
        top_n = top_n or 10
        if "rank" in df.columns:
            df["rank"] = pd.to_numeric(df["rank"], errors="coerce")

        # Get previous period
        periods_all = get_sorted_periods("by_channel", ascending=False)
        idx = next((i for i,x in enumerate(periods_all) if x==period), None)
        prev_period = periods_all[idx+1] if idx is not None and idx+1<len(periods_all) else None
        df_prev = pd.DataFrame()
        tanggal_prev = ""
        if prev_period:
            pp = prev_period.rsplit(" ",1)
            tanggal_prev = pp[0].strip()
            df_prev = fix_types(load("by_channel"))
            df_prev = df_prev[(df_prev["tanggal"]==tanggal_prev)&
                              (df_prev["tahun"]==int(pp[1]))].copy()
            if genres and not df_prev.empty:
                df_prev = df_prev[df_prev["genre"].isin(genres)]

        # Auto-calculate weekly growth from prev period if missing
        df = _calc_weekly_growth(df, df_prev)

        top_df = df.nsmallest(top_n,"rank") if "rank" in df.columns else df.head(top_n)
        bot_df = df.nlargest(BOTTOM_N_CHANNELS,"rank") \
                 if "rank" in df.columns else df.tail(BOTTOM_N_CHANNELS)

        # Scatter WH vs growth
        def to_pct(v):
            try: return float(v)*100 if abs(float(v))<=1 else float(v)
            except: return 0
        df_sc = top_df.copy()
        df_sc["wg_pct"] = df_sc.get("weekly_growth",
            pd.Series(0, index=df_sc.index)).apply(to_pct)
        fig_sc = go.Figure(go.Scatter(
            x=df_sc["watch_hour"].apply(float), y=df_sc["wg_pct"],
            mode="markers+text",
            marker=dict(size=13,
                        color=df_sc["wg_pct"].apply(lambda v:"#16a34a" if v>=0 else "#dc2626"),
                        opacity=0.85, line=dict(width=1,color="white")),
            text=df_sc["channel_name"], textposition="top center", textfont=dict(size=9),
            hovertemplate="<b>%{text}</b><br>WH: %{x:,.0f}<br>Growth: %{y:.1f}%<extra></extra>",
        ))
        fig_sc.add_hline(y=0, line_dash="dash", line_color="#94a3b8", line_width=1)
        fig_sc.update_layout(
            plot_bgcolor="white", paper_bgcolor="white",
            margin=dict(l=40,r=20,t=10,b=40),
            xaxis=dict(title="Watch Hour", tickfont=dict(size=10),
                       showgrid=True, gridcolor="#f1f5f9"),
            yaxis=dict(title="Weekly Growth (%)", tickfont=dict(size=10),
                       showgrid=True, gridcolor="#f1f5f9"),
            height=320,
        )

        # Insights
        insight_lines = []
        if not top_df.empty:
            t = top_df.iloc[0]
            wg = to_pct(t.get("weekly_growth",0))
            insight_lines.append(
                f"🏆 Channel #1: **{t['channel_name']}** "
                f"({float(t.get('watch_hour',0)):,.0f} jam, "
                f"{'▲' if wg>=0 else '▼'} {abs(wg):.1f}%)."
            )
        if not df_prev.empty and not top_df.empty:
            total_curr = float(top_df["watch_hour"].sum())
            total_prev = float(df_prev["watch_hour"].sum())
            if total_prev > 0:
                delta = (total_curr-total_prev)/total_prev*100
                insight_lines.append(
                    f"{'📈' if delta>=0 else '📉'} Total WH top {top_n} "
                    f"{'naik' if delta>=0 else 'turun'} **{abs(delta):.1f}%** "
                    f"vs {tanggal_prev}."
                )
        insight_block = html.Div(className="insight-box", children=[
            html.Div("💡 Insight", style={"fontWeight":"700","fontSize":"12px",
                     "color":"#1a2744","marginBottom":"8px"}),
            *[dcc.Markdown(l, style={"marginBottom":"4px","fontSize":"12.5px",
                                      "color":"#1a2744","lineHeight":"1.5"})
              for l in insight_lines],
        ]) if insight_lines else html.Div()

        cards = []
        if mode=="compare" and not df_prev.empty:
            cards.append(html.Div(className="chart-card", children=[
                html.Div(className="chart-card-header", children=[
                    html.Div([html.Div("Perbandingan Minggu Ini vs Minggu Lalu",
                                       className="chart-card-title"),
                              html.Div(f"{tanggal} vs {tanggal_prev}",
                                       className="chart-card-subtitle")])]),
                dcc.Graph(figure=_compare_bar(top_df,df_prev,top_n,tanggal,tanggal_prev),
                          config={"displayModeBar":False},
                          style={"height":"360px"}, responsive=True),
            ]))

        bar_h = max(280, len(top_df.head(10))*40+60)
        cards.append(html.Div(className="chart-grid-2", children=[
            html.Div(className="chart-card", children=[
                html.Div(className="chart-card-header", children=[
                    html.Div([html.Div(f"Top {top_n} Channel — Watch Hour",
                                       className="chart-card-title"),
                              html.Div("Periode terpilih",
                                       className="chart-card-subtitle")])]),
                dcc.Graph(figure=_bar_chart(top_df, f"Top {top_n}"),
                          config={"displayModeBar":False},
                          style={"height":f"{bar_h}px"}, responsive=True),
            ]),
            html.Div(className="chart-card", children=[
                html.Div(className="chart-card-header", children=[
                    html.Div([html.Div("Watch Hour vs Weekly Growth",
                                       className="chart-card-title"),
                              html.Div("🟢 naik  🔴 turun vs minggu lalu",
                                       className="chart-card-subtitle")])]),
                dcc.Graph(figure=fig_sc, config={"displayModeBar":False},
                          style={"height":"320px"}, responsive=True),
            ]),
        ]))
        cards += [
            html.Div(className="chart-card", children=[
                html.Div(className="chart-card-header", children=[
                    html.Div(f"🟢 Top {top_n} Channels", className="chart-card-title",
                             style={"color":"#16a34a"})]),
                _channel_table(top_df),
            ]),
            html.Div(style={"height":"4px"}),
            html.Div(className="chart-card", children=[
                html.Div(className="chart-card-header", children=[
                    html.Div(f"🔴 Bottom {BOTTOM_N_CHANNELS} Channels",
                             className="chart-card-title", style={"color":"#dc2626"})]),
                _channel_table(bot_df),
            ]),
        ]
        return html.Div(cards), tanggal, insight_block
