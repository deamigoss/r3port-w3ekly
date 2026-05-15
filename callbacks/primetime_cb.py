"""callbacks/primetime_cb.py"""
import pandas as pd
import plotly.graph_objects as go
from dash import html, dcc, Input, Output
from utils.db import load_primetime, get_latest_period

DAYPARTS = ["02.00 - 05.59","06.00 - 09.59","10.00 - 13.59",
            "14.00 - 17.59","18.00 - 21.59","22.00 - 01.59"]
PRIMETIME = "18.00 - 21.59"
PALETTE   = ["#2563eb","#c026d3","#16a34a","#d97706","#dc2626",
             "#0891b2","#7c3aed","#db2777","#059669","#ea580c",
             "#be185d","#0369a1","#15803d","#b45309","#7e22ce"]


def _pivot(df_long):
    if df_long.empty: return pd.DataFrame()
    df_p = df_long.pivot_table(
        index="daypart", columns="channel",
        values="share_pct", aggfunc="mean"
    ).reset_index().rename(columns={"daypart":"DAYPART"})
    dp_order = {dp:i for i,dp in enumerate(DAYPARTS)}
    df_p["_o"] = df_p["DAYPART"].map(dp_order).fillna(99)
    return df_p.sort_values("_o").drop(columns=["_o"])


def _heatmap(df_wide, title):
    if df_wide.empty: return go.Figure()
    channels = [c for c in df_wide.columns if c != "DAYPART"]
    dps = list(df_wide["DAYPART"])
    z, yl = [], []
    for ch in channels:
        z.append([df_wide[df_wide["DAYPART"]==dp][ch].values[0]*100
                  if dp in df_wide["DAYPART"].values else 0 for dp in dps])
        yl.append(ch)
    pt_idx = dps.index(PRIMETIME) if PRIMETIME in dps else -1
    fig = go.Figure(go.Heatmap(
        z=z, x=dps, y=yl,
        colorscale=[[0,"#dbeafe"],[0.35,"#60a5fa"],[0.65,"#2563eb"],[1,"#1a2744"]],
        text=[[f"{v:.1f}%" for v in row] for row in z],
        texttemplate="%{text}", textfont=dict(size=10),
        showscale=True,
        colorbar=dict(title="Share%",thickness=12,len=0.8,titlefont=dict(size=10)),
    ))
    if pt_idx >= 0:
        fig.add_shape(type="rect",
            x0=pt_idx-.5, x1=pt_idx+.5, y0=-.5, y1=len(yl)-.5,
            line=dict(color="#c026d3",width=2.5),
            fillcolor="rgba(192,38,211,0.07)")
    fig.update_layout(
        title=dict(text=title,font=dict(size=11,color="#1a2744"),x=0),
        plot_bgcolor="white", paper_bgcolor="white",
        margin=dict(l=10,r=20,t=36,b=70),
        xaxis=dict(tickfont=dict(size=10),tickangle=-25),
        yaxis=dict(tickfont=dict(size=10),autorange="reversed"),
        height=max(200, len(yl)*46+90),
    )
    return fig


def _bar(df_wide, title):
    if df_wide.empty: return go.Figure()
    pt = df_wide[df_wide["DAYPART"]==PRIMETIME]
    if pt.empty: return go.Figure()
    channels = [c for c in df_wide.columns if c != "DAYPART"]
    vals = [float(pt[ch].values[0])*100 for ch in channels if ch in pt.columns]
    names = [ch for ch in channels if ch in pt.columns]
    pairs = sorted(zip(vals,names), reverse=True)
    vs = [v for v,_ in pairs]; ns = [n for _,n in pairs]
    max_v = max(vs) if vs else 1
    fig = go.Figure(go.Bar(
        x=ns, y=vs,
        marker_color=["#1a2744" if i==0 else PALETTE[i%len(PALETTE)]
                      for i in range(len(ns))],
        text=[f"{v:.1f}%" for v in vs],
        textposition="outside", textfont=dict(size=10),
    ))
    fig.update_layout(
        title=dict(text=f"Prime Time 18.00–21.59 · {title}",
                   font=dict(size=11,color="#1a2744"),x=0),
        plot_bgcolor="white", paper_bgcolor="white",
        margin=dict(l=10,r=10,t=36,b=100),
        xaxis=dict(tickfont=dict(size=9),tickangle=-40,automargin=True),
        yaxis=dict(tickfont=dict(size=10),showgrid=True,gridcolor="#f1f5f9",
                   title="Share %",range=[0, max_v*1.28]),
        bargap=0.3, height=300,
    )
    return fig


def _line(df_wide, title):
    if df_wide.empty: return go.Figure()
    channels = [c for c in df_wide.columns if c != "DAYPART"]
    dps = list(df_wide["DAYPART"])
    fig = go.Figure()
    for i, ch in enumerate(channels):
        fig.add_trace(go.Scatter(
            x=dps,
            y=[df_wide[df_wide["DAYPART"]==dp][ch].values[0]*100
               if dp in df_wide["DAYPART"].values else 0 for dp in dps],
            name=ch, mode="lines+markers",
            line=dict(color=PALETTE[i%len(PALETTE)],width=2),
            marker=dict(size=7),
        ))
    fig.add_vrect(x0=PRIMETIME,x1=PRIMETIME,
                  fillcolor="rgba(192,38,211,.1)",layer="below",line_width=0)
    fig.update_layout(
        title=dict(text=title,font=dict(size=11,color="#1a2744"),x=0),
        plot_bgcolor="white", paper_bgcolor="white",
        margin=dict(l=40,r=10,t=36,b=70),
        xaxis=dict(tickfont=dict(size=10),tickangle=-25),
        yaxis=dict(title="Share %",tickfont=dict(size=10),
                   showgrid=True,gridcolor="#f1f5f9"),
        legend=dict(font=dict(size=9),orientation="h",y=1.15,x=0,xanchor="left"),
        hovermode="x unified", height=300,
    )
    return fig


def _section_card(label, platform, df_long):
    df_wide = _pivot(df_long)
    if df_wide.empty: return html.Div()
    chs = [c for c in df_wide.columns if c != "DAYPART"]
    hh  = max(200, len(chs)*46+90)
    return html.Div([
        html.Div(style={"display":"flex","alignItems":"center","gap":"10px",
                        "marginBottom":"12px","marginTop":"4px"}, children=[
            html.Div(style={"width":"4px","height":"20px","borderRadius":"2px",
                            "background":"linear-gradient(#c026d3,#2563eb)"}),
            html.Div(f"{label} — {platform}",
                     style={"fontFamily":"Syne,sans-serif","fontWeight":"800",
                            "fontSize":"14px","color":"#1a2744"}),
        ]),
        html.Div(className="chart-grid-2", children=[
            html.Div(className="chart-card", children=[
                dcc.Graph(figure=_heatmap(df_wide,f"Heatmap — {label} ({platform})"),
                          config={"displayModeBar":False},
                          style={"height":f"{hh}px"}, responsive=True),
            ]),
            html.Div(className="chart-card", children=[
                dcc.Graph(figure=_bar(df_wide,f"{label} — {platform}"),
                          config={"displayModeBar":False},
                          style={"height":"300px"}, responsive=True),
            ]),
        ]),
        html.Div(className="chart-card", children=[
            html.Div(className="chart-card-header", children=[
                html.Div([
                    html.Div("Tren Share per Daypart", className="chart-card-title"),
                    html.Div("Klik legend untuk show/hide channel",
                             className="chart-card-subtitle"),
                ]),
            ]),
            dcc.Graph(figure=_line(df_wide,f"Tren Daypart — {label} ({platform})"),
                      config={"displayModeBar":True,
                              "modeBarButtonsToRemove":["lasso2d","select2d"]},
                      style={"height":"300px"}, responsive=True),
        ]),
    ])


def get_primetime_content():
    tanggal, tahun = get_latest_period("by_genre")
    period = f"{tanggal} {tahun}" if tanggal else "—"
    df_all = load_primetime()
    if df_all.empty:
        return html.Div([
            html.Div(className="section-header", children=[
                html.H2("Prime Time Analysis"), html.Div(className="section-line"),
            ]),
            html.Div(className="alert alert-info", children=[
                html.Strong("Belum ada data Prime Time. "),
                "Upload file Excel dengan sheet 'Prime Time (Ori)'.",
            ]),
        ])

    table_labels = sorted(df_all["table_label"].unique().tolist())
    platforms    = sorted(df_all["platform"].unique().tolist())
    label_opts   = [{"label":l,"value":l} for l in table_labels]
    plat_opts    = [{"label":p,"value":p} for p in platforms]

    return html.Div([
        html.Div(className="section-header", children=[
            html.H2("Prime Time Analysis"),
            html.Div(className="section-line"),
            html.Span(period, className="period-chip"),
        ]),
        html.Div(className="filter-bar", children=[
            html.Div(className="filter-group", children=[
                html.Label("Platform"),
                dcc.Dropdown(id="pt-platform-filter",options=plat_opts,
                             value=None,multi=True,placeholder="Semua platform",
                             style={"fontSize":"12.5px","minWidth":"200px"}),
            ]),
            html.Div(className="filter-group", children=[
                html.Label("Tabel / Grup"),
                dcc.Dropdown(id="pt-label-filter",options=label_opts,
                             value=None,multi=True,placeholder="Semua grup",
                             style={"fontSize":"12.5px","minWidth":"200px"}),
            ]),
        ]),
        html.Div(className="insight-box", style={"marginBottom":"14px"}, children=[
            html.Div(style={"display":"flex","gap":"24px","alignItems":"center",
                            "flexWrap":"wrap","fontSize":"12px"}, children=[
                html.Div([html.Span("⭐ "), html.Strong("Prime Time"),
                          " = 18.00–21.59",
                          html.Span(" (border ungu di heatmap)",
                                    style={"color":"#c026d3","marginLeft":"4px"})]),
                html.Div("🔵 Heatmap: biru gelap = share lebih tinggi"),
                html.Div("📈 Line chart: klik legend untuk filter channel"),
                html.Div("📊 Bar: ranking channel di slot prime time"),
            ]),
        ]),
        html.Div(id="pt-charts-area"),
    ])


def register(app):
    @app.callback(
        Output("pt-charts-area","children"),
        Input("pt-platform-filter","value"),
        Input("pt-label-filter","value"),
    )
    def update(platforms, labels):
        df_all = load_primetime()
        if df_all.empty:
            return html.Div(className="alert alert-info",
                            children="Belum ada data Prime Time.")
        if platforms: df_all = df_all[df_all["platform"].isin(platforms)]
        if labels:    df_all = df_all[df_all["table_label"].isin(labels)]

        sections = []
        for lbl in sorted(df_all["table_label"].unique()):
            for plat in sorted(df_all[df_all["table_label"]==lbl]["platform"].unique()):
                df_sub = df_all[(df_all["table_label"]==lbl)&(df_all["platform"]==plat)]
                sections.append(_section_card(lbl, plat, df_sub))
                sections.append(html.Hr(style={"border":"none",
                    "borderTop":"1px solid #e2e8f0","margin":"8px 0 14px"}))

        return html.Div(sections) if sections else \
               html.Div(className="alert alert-info",
                        children="Tidak ada data untuk filter yang dipilih.")
