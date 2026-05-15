"""callbacks/inhouse_cb.py"""
import pandas as pd
import plotly.graph_objects as go
from dash import html, dcc, Input, Output
from utils.db import load, get_latest_period
from utils.type_fix import fix_types
from utils.date_utils import get_sorted_periods

PALETTE = ["#2563eb","#c026d3","#16a34a","#d97706","#dc2626",
           "#0891b2","#7c3aed","#db2777","#059669","#ea580c"]


def get_inhouse_content():
    df_all  = fix_types(load("by_inhouse"))
    periods = get_sorted_periods("by_inhouse", ascending=False)
    tanggal, tahun = get_latest_period("by_inhouse")
    latest = f"{tanggal} {tahun}" if tanggal else None
    if df_all.empty or not latest:
        return html.Div([
            html.Div(className="section-header",children=[
                html.H2("In-House Channel"),html.Div(className="section-line")]),
            html.Div(className="alert alert-info",children="Belum ada data."),
        ])
    genre_opts = [{"label":g,"value":g} for g in sorted(df_all["genre"].dropna().unique())]
    return html.Div([
        html.Div(className="section-header",children=[
            html.H2("In-House Channel"),html.Div(className="section-line"),
            html.Span(id="ih-period-chip",className="period-chip",
                      children=f"{tanggal} {tahun}"),
        ]),
        html.Div(className="filter-bar",children=[
            html.Div(className="filter-group",children=[
                html.Label("Mode Tampilan"),
                dcc.Dropdown(id="ih-mode-filter",
                             options=[{"label":"Minggu ini vs minggu lalu","value":"compare"},
                                      {"label":"Satu periode","value":"single"}],
                             value="compare",clearable=False,
                             style={"fontSize":"12.5px","minWidth":"240px"}),
            ]),
            html.Div(className="filter-group",children=[
                html.Label("Pilih Periode"),
                dcc.Dropdown(id="ih-period-filter",
                             options=[{"label":p,"value":p} for p in periods],
                             value=latest,clearable=False,
                             style={"fontSize":"12.5px","minWidth":"200px"}),
            ]),
            html.Div(className="filter-group",children=[
                html.Label("Filter Genre"),
                dcc.Dropdown(id="ih-genre-filter",options=genre_opts,value=None,
                             multi=True,placeholder="Semua genre",
                             style={"fontSize":"12.5px","minWidth":"180px"}),
            ]),
            html.Div(className="filter-group",children=[
                html.Label("Metrik"),
                dcc.Dropdown(id="ih-metric-filter",
                             options=[{"label":"Watch Hour","value":"watch_hour"},
                                      {"label":"View Count","value":"view_count"}],
                             value="watch_hour",clearable=False,
                             style={"fontSize":"12.5px","minWidth":"140px"}),
            ]),
        ]),
        html.Div(id="ih-insight-box"),
        html.Div(id="inhouse-charts-area"),
    ])


def register(app):
    @app.callback(
        Output("inhouse-charts-area","children"),
        Output("ih-period-chip","children"),
        Output("ih-insight-box","children"),
        Input("ih-period-filter","value"),
        Input("ih-mode-filter","value"),
        Input("ih-genre-filter","value"),
        Input("ih-metric-filter","value"),
    )
    def update(period, mode, genres, metric):
        df_all = fix_types(load("by_inhouse"))
        if df_all.empty or not period:
            return html.Div(className="alert alert-info",children="Pilih periode."),"—",""
        p = period.rsplit(" ",1)
        tanggal, tahun = p[0].strip(), int(p[1])
        df = df_all[(df_all["tanggal"]==tanggal)&(df_all["tahun"]==tahun)].copy()
        if genres: df = df[df["genre"].isin(genres)]
        metric = metric or "watch_hour"
        ml = "Watch Hour" if metric=="watch_hour" else "View Count"
        df = df.sort_values(metric,ascending=False).reset_index(drop=True)
        n = len(df); h = max(280, n*44+60)

        # Previous period
        periods_all = get_sorted_periods("by_inhouse", ascending=False)
        idx = next((i for i,x in enumerate(periods_all) if x==period), None)
        prev_period = periods_all[idx+1] if idx is not None and idx+1<len(periods_all) else None
        df_prev = pd.DataFrame()
        tanggal_prev = ""
        if prev_period:
            pp = prev_period.rsplit(" ",1)
            tanggal_prev = pp[0].strip()
            df_prev = fix_types(load("by_inhouse"))
            df_prev = df_prev[(df_prev["tanggal"]==tanggal_prev)&
                              (df_prev["tahun"]==int(pp[1]))].copy()
            if genres and not df_prev.empty:
                df_prev = df_prev[df_prev["genre"].isin(genres)]

        # Bar chart
        df_bar = df.sort_values(metric, ascending=True)
        max_val = float(df_bar[metric].max()) if not df_bar.empty else 1
        fig_bar = go.Figure(go.Bar(
            y=df_bar["channel_name"], x=df_bar[metric].apply(float), orientation="h",
            marker_color=[PALETTE[i%len(PALETTE)] for i in range(len(df_bar))],
            text=df_bar[metric].apply(lambda v: f"{float(v):,.0f}"),
            textposition="outside", textfont=dict(size=11),
        ))
        fig_bar.update_layout(
            plot_bgcolor="white", paper_bgcolor="white",
            margin=dict(l=10, r=90, t=10, b=20),
            xaxis=dict(title=ml, tickfont=dict(size=10),
                       showgrid=True, gridcolor="#f1f5f9", automargin=True,
                       range=[0, max_val*1.22]),
            yaxis=dict(tickfont=dict(size=12), automargin=True),
            bargap=0.28, height=h,
        )

        # Compare bar
        fig_compare = None
        if mode=="compare" and not df_prev.empty:
            ch_names = df["channel_name"].tolist()
            curr_vals = [float(df[df["channel_name"]==c][metric].sum()) for c in ch_names]
            prev_vals = [float(df_prev[df_prev["channel_name"]==c][metric].sum())
                         if not df_prev.empty else 0 for c in ch_names]
            max_cv = max(max(curr_vals or [1]), max(prev_vals or [1]))
            fig_compare = go.Figure([
                go.Bar(name=tanggal, x=ch_names, y=curr_vals,
                       marker_color="#2563eb",
                       text=[f"{v:,.0f}" for v in curr_vals],
                       textposition="outside", textfont=dict(size=9)),
                go.Bar(name=tanggal_prev, x=ch_names, y=prev_vals,
                       marker_color="#94a3b8",
                       text=[f"{v:,.0f}" for v in prev_vals],
                       textposition="outside", textfont=dict(size=9)),
            ])
            fig_compare.update_layout(
                barmode="group", plot_bgcolor="white", paper_bgcolor="white",
                margin=dict(l=10,r=10,t=30,b=80),
                xaxis=dict(tickfont=dict(size=9),tickangle=-35,automargin=True),
                yaxis=dict(title=ml,tickfont=dict(size=10),showgrid=True,
                           gridcolor="#f1f5f9",range=[0,max_cv*1.22]),
                legend=dict(orientation="h",y=1.12,font=dict(size=10)),
                height=360,
            )

        # Scatter WH vs View Count
        fig_sc = None
        if "view_count" in df.columns and df["view_count"].notna().any():
            fig_sc = go.Figure(go.Scatter(
                x=df["watch_hour"].apply(float), y=df["view_count"].apply(float),
                mode="markers+text",
                marker=dict(size=13,
                            color=[PALETTE[i%len(PALETTE)] for i in range(n)],
                            opacity=0.85, line=dict(width=1,color="white")),
                text=df["channel_name"], textposition="top center", textfont=dict(size=9),
                hovertemplate="<b>%{text}</b><br>WH: %{x:,.0f}<br>VC: %{y:,.0f}<extra></extra>",
            ))
            fig_sc.update_layout(
                plot_bgcolor="white", paper_bgcolor="white",
                margin=dict(l=40,r=20,t=10,b=40),
                xaxis=dict(title="Watch Hour",tickfont=dict(size=10),
                           showgrid=True,gridcolor="#f1f5f9"),
                yaxis=dict(title="View Count",tickfont=dict(size=10),
                           showgrid=True,gridcolor="#f1f5f9"),
                height=h,
            )

        # Insights
        insight_lines = []
        if not df.empty:
            top = df.iloc[0]
            insight_lines.append(
                f"🏆 In-house terpopuler: **{top['channel_name']}** "
                f"({float(top.get(metric,0)):,.0f} {ml})."
            )
        if not df_prev.empty and not df.empty:
            total_curr = float(df[metric].sum())
            total_prev = float(df_prev[metric].sum() if metric in df_prev.columns else 0)
            if total_prev > 0:
                delta = (total_curr-total_prev)/total_prev*100
                insight_lines.append(
                    f"{'📈' if delta>=0 else '📉'} Total {ml} "
                    f"{'naik' if delta>=0 else 'turun'} **{abs(delta):.1f}%** "
                    f"vs {tanggal_prev}."
                )
        insight_block = html.Div(className="insight-box",children=[
            html.Div("💡 Insight",style={"fontWeight":"700","fontSize":"12px",
                     "color":"#1a2744","marginBottom":"8px"}),
            *[dcc.Markdown(l,style={"marginBottom":"4px","fontSize":"12.5px",
                                     "color":"#1a2744","lineHeight":"1.5"})
              for l in insight_lines],
        ]) if insight_lines else html.Div()

        # Table
        rows=[]
        for i,row in df.iterrows():
            sp = row.get("share_pct",0)
            try: sp_d = f"{float(sp)*100:.3f}%" if float(sp)<1 else f"{float(sp):.3f}%"
            except: sp_d = "—"
            rows.append(html.Tr(style={"background":"#f8fafc" if i%2==0 else "#fff"},children=[
                html.Td(str(int(float(row.get("rank",0)))) if row.get("rank") else "—",
                        style={"textAlign":"center","color":"#94a3b8"}),
                html.Td(html.Span("█",style={"color":PALETTE[i%len(PALETTE)],"fontSize":"15px"}),
                        style={"textAlign":"center"}),
                html.Td(row.get("channel_name",""),style={"fontWeight":"500"}),
                html.Td(row.get("genre",""),style={"color":"#475569"}),
                html.Td(f"{float(row.get('watch_hour',0)):,.1f}",style={"textAlign":"right"}),
                html.Td(f"{float(row.get('view_count',0)):,.0f}" if row.get("view_count") else "—",
                        style={"textAlign":"right"}),
                html.Td(sp_d,style={"textAlign":"center"}),
            ]))

        cards = []
        if fig_compare:
            cards.append(html.Div(className="chart-card",children=[
                html.Div(className="chart-card-header",children=[
                    html.Div([html.Div("Perbandingan Minggu Ini vs Minggu Lalu",
                                       className="chart-card-title"),
                              html.Div(f"{tanggal} vs {tanggal_prev}",
                                       className="chart-card-subtitle")])]),
                dcc.Graph(figure=fig_compare,config={"displayModeBar":False},
                          style={"height":"360px"},responsive=True),
            ]))

        grid_children = [html.Div(className="chart-card",children=[
            html.Div(className="chart-card-header",children=[
                html.Div([html.Div(f"In-House — {ml}",className="chart-card-title"),
                          html.Div("Diurutkan berdasarkan metrik terpilih",
                                   className="chart-card-subtitle")])]),
            dcc.Graph(figure=fig_bar,config={"displayModeBar":False},
                      style={"height":f"{h}px"},responsive=True),
        ])]
        if fig_sc:
            grid_children.append(html.Div(className="chart-card",children=[
                html.Div(className="chart-card-header",children=[
                    html.Div([html.Div("Watch Hour vs View Count",className="chart-card-title"),
                              html.Div("Efisiensi channel in-house",
                                       className="chart-card-subtitle")])]),
                dcc.Graph(figure=fig_sc,config={"displayModeBar":False},
                          style={"height":f"{h}px"},responsive=True),
            ]))

        cards.append(html.Div(className="chart-grid-2" if fig_sc else "",
                              children=grid_children))
        cards.append(html.Div(className="chart-card",children=[
            html.Div(className="chart-card-header",children=[
                html.Div("Detail In-House Channel",className="chart-card-title")]),
            html.Table([
                html.Thead(html.Tr([html.Th(h2,style={"textAlign":"center"
                           if h2 not in ["Channel","Genre"] else "left"})
                           for h2 in ["Rank","","Channel","Genre",
                                      "Watch Hour","View Count","Share"]])),
                html.Tbody(rows),
            ]),
        ]))
        return html.Div(cards), tanggal, insight_block
