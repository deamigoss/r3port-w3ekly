"""callbacks/channel_per_genre_cb.py"""
import pandas as pd
import plotly.graph_objects as go
from dash import html, dcc, Input, Output
from utils.db import load, get_latest_period
from callbacks.channel_cb import _calc_weekly_growth
from utils.type_fix import fix_types
from utils.date_utils import get_sorted_periods

PALETTE = ["#2563eb","#c026d3","#16a34a","#d97706","#dc2626",
           "#0891b2","#7c3aed","#db2777","#059669","#ea580c"]


def _badge_cagr(val):
    if val is None or (isinstance(val,float) and pd.isna(val)):
        return html.Span("—",style={"color":"#94a3b8"})
    v = float(val)*100 if abs(float(val))<=1 else float(val)
    c  = "#16a34a" if v>=0 else "#dc2626"
    bg = "#dcfce7" if v>=0 else "#fee2e2"
    return html.Span(f"{'▲' if v>=0 else '▼'} {abs(v):.2f}%",
                     style={"background":bg,"color":c,"padding":"2px 7px",
                            "borderRadius":"12px","fontSize":"11px","fontWeight":"600"})


def get_cpg_content():
    df_all  = fix_types(load("by_channel_per_genre"))
    periods = get_sorted_periods("by_channel_per_genre", ascending=False)
    tanggal, tahun = get_latest_period("by_channel_per_genre")
    latest = f"{tanggal} {tahun}" if tanggal else None
    if df_all.empty or not latest:
        return html.Div([
            html.Div(className="section-header",children=[
                html.H2("Channel by Genre"),html.Div(className="section-line")]),
            html.Div(className="alert alert-info",
                     children="Belum ada data. Upload file Excel dengan sheet 'By Channel Per Genre'."),
        ])
    genre_opts = [{"label":g,"value":g}
                  for g in sorted(df_all["genre"].dropna().unique())]
    return html.Div([
        html.Div(className="section-header",children=[
            html.H2("Channel by Genre"),html.Div(className="section-line"),
            html.Span(id="cpg-period-chip",className="period-chip",
                      children=f"{tanggal} {tahun}"),
        ]),
        html.Div(className="filter-bar",children=[
            html.Div(className="filter-group",children=[
                html.Label("Mode Tampilan"),
                dcc.Dropdown(id="cpg-mode-filter",
                             options=[{"label":"Minggu ini vs minggu lalu","value":"compare"},
                                      {"label":"Satu periode","value":"single"}],
                             value="compare",clearable=False,
                             style={"fontSize":"12.5px","minWidth":"240px"}),
            ]),
            html.Div(className="filter-group",children=[
                html.Label("Pilih Periode"),
                dcc.Dropdown(id="cpg-period-filter",
                             options=[{"label":p,"value":p} for p in periods],
                             value=latest,clearable=False,
                             style={"fontSize":"12.5px","minWidth":"200px"}),
            ]),
            html.Div(className="filter-group",children=[
                html.Label("Pilih Genre"),
                dcc.Dropdown(id="cpg-genre-filter",options=genre_opts,value=None,
                             placeholder="Pilih genre...",
                             style={"fontSize":"12.5px","minWidth":"200px"}),
            ]),
            html.Div(className="filter-group",children=[
                html.Label("Top N Channel"),
                dcc.Dropdown(id="cpg-topn-filter",
                             options=[{"label":f"Top {n}","value":n}
                                      for n in [5,10,15,20]],
                             value=10,clearable=False,
                             style={"fontSize":"12.5px","minWidth":"110px"}),
            ]),
        ]),
        html.Div(id="cpg-insight-box"),
        html.Div(id="cpg-charts-area"),
    ])


def register(app):
    @app.callback(
        Output("cpg-charts-area","children"),
        Output("cpg-period-chip","children"),
        Output("cpg-insight-box","children"),
        Input("cpg-period-filter","value"),
        Input("cpg-mode-filter","value"),
        Input("cpg-genre-filter","value"),
        Input("cpg-topn-filter","value"),
    )
    def update(period, mode, genre, top_n):
        df_all = fix_types(load("by_channel_per_genre"))
        if df_all.empty or not period:
            return html.Div(className="alert alert-info",
                            children="Pilih periode."),"—",""
        p = period.rsplit(" ",1)
        tanggal, tahun = p[0].strip(), int(p[1])
        df = df_all[(df_all["tanggal"]==tanggal)&(df_all["tahun"]==tahun)].copy()

        # Previous period
        periods_all = get_sorted_periods("by_channel_per_genre", ascending=False)
        idx = next((i for i,x in enumerate(periods_all) if x==period), None)
        prev_period = periods_all[idx+1] if idx is not None and idx+1<len(periods_all) else None
        df_prev_all = pd.DataFrame()
        tanggal_prev = ""
        if prev_period:
            pp = prev_period.rsplit(" ",1)
            tanggal_prev = pp[0].strip()
            df_prev_all = fix_types(load("by_channel_per_genre"))
            df_prev_all = df_prev_all[(df_prev_all["tanggal"]==tanggal_prev)&
                                      (df_prev_all["tahun"]==int(pp[1]))].copy()

        # Insights (before genre filter)
        insight_lines = []
        n_genres = df["genre"].nunique() if "genre" in df.columns else 0
        n_ch = df["channel_name"].nunique()
        insight_lines.append(f"📊 Data periode ini: **{n_ch} channel** dari **{n_genres} genre**.")
        if genre:
            df_g = df[df["genre"]==genre]
            if not df_g.empty:
                top_g = df_g.nlargest(1,"watch_hour").iloc[0]
                insight_lines.append(
                    f"🏆 Top channel di **{genre}**: "
                    f"**{top_g['channel_name']}** ({float(top_g['watch_hour']):,.0f} jam)."
                )
                if not df_prev_all.empty:
                    df_pg = df_prev_all[df_prev_all["genre"]==genre]
                    if not df_pg.empty:
                        curr_t = float(df_g["watch_hour"].sum())
                        prev_t = float(df_pg["watch_hour"].sum())
                        if prev_t > 0:
                            delta = (curr_t-prev_t)/prev_t*100
                            insight_lines.append(
                                f"{'📈' if delta>=0 else '📉'} Total WH genre **{genre}** "
                                f"{'naik' if delta>=0 else 'turun'} **{abs(delta):.1f}%** "
                                f"vs {tanggal_prev}."
                            )
        else:
            top_genre = df.groupby("genre")["watch_hour"].sum().idxmax() \
                if "genre" in df.columns and not df.empty else "—"
            top_wh = float(df.groupby("genre")["watch_hour"].sum().max()) \
                if "genre" in df.columns and not df.empty else 0
            insight_lines.append(
                f"🎭 Genre watch hour tertinggi: **{top_genre}** ({top_wh:,.0f} jam)."
            )

        insight_block = html.Div(className="insight-box",children=[
            html.Div("💡 Insight",style={"fontWeight":"700","fontSize":"12px",
                     "color":"#1a2744","marginBottom":"8px"}),
            *[dcc.Markdown(l,style={"marginBottom":"4px","fontSize":"12.5px",
                                     "color":"#1a2744","lineHeight":"1.5"})
              for l in insight_lines],
        ]) if insight_lines else html.Div()

        # Auto-calculate weekly growth from prev period if missing
        if not df_prev_all.empty:
            df = _calc_weekly_growth(df, df_prev_all)

        # Apply genre filter
        if genre:
            df = df[df["genre"]==genre]
        top_n = top_n or 10
        if "rank" in df.columns:
            df["rank"] = pd.to_numeric(df["rank"],errors="coerce")
        df = df.sort_values("watch_hour",ascending=False).reset_index(drop=True)
        df_top = df.head(top_n)
        h = max(300, len(df_top)*44+60)

        if df_top.empty:
            return html.Div(className="alert alert-info",
                            children="Tidak ada data untuk filter ini."),tanggal,insight_block

        # Chart 1: Bar
        df_bar = df_top.sort_values("watch_hour",ascending=True)
        max_wh = float(df_bar["watch_hour"].max()) if not df_bar.empty else 1
        fig_bar = go.Figure(go.Bar(
            y=df_bar["channel_name"], x=df_bar["watch_hour"].apply(float),
            orientation="h",
            marker_color=[PALETTE[i%len(PALETTE)] for i in range(len(df_bar))],
            text=df_bar["watch_hour"].apply(lambda v:f"{float(v):,.0f}"),
            textposition="outside",textfont=dict(size=11),
        ))
        fig_bar.update_layout(
            plot_bgcolor="white",paper_bgcolor="white",
            margin=dict(l=10,r=90,t=10,b=20),
            xaxis=dict(title="Watch Hour",tickfont=dict(size=10),
                       showgrid=True,gridcolor="#f1f5f9",automargin=True,
                       range=[0,max_wh*1.22]),
            yaxis=dict(tickfont=dict(size=11),automargin=True),
            bargap=0.28,height=h,
        )

        # Chart 2: Donut
        fig_donut = go.Figure(go.Pie(
            labels=df_top["channel_name"],
            values=df_top["watch_hour"].apply(float),
            hole=0.42,marker=dict(colors=PALETTE[:len(df_top)]),
            textinfo="percent",textfont=dict(size=11),
            hovertemplate="<b>%{label}</b><br>WH: %{value:,.0f}<br>%{percent}<extra></extra>",
        ))
        fig_donut.update_layout(
            plot_bgcolor="white",paper_bgcolor="white",
            margin=dict(l=10,r=20,t=10,b=10),
            legend=dict(font=dict(size=9),orientation="v",x=1.02,y=0.5,xanchor="left"),
            height=h,
        )

        # Chart 3: Compare (if mode=compare)
        fig_compare = None
        if mode=="compare" and not df_prev_all.empty:
            df_prev_f = df_prev_all[df_prev_all["genre"]==genre].copy() if genre else df_prev_all.copy()
            if not df_prev_f.empty:
                ch_names = df_top["channel_name"].tolist()
                curr_vals = [float(df_top[df_top["channel_name"]==c]["watch_hour"].sum())
                             for c in ch_names]
                prev_vals = [float(df_prev_f[df_prev_f["channel_name"]==c]["watch_hour"].sum())
                             for c in ch_names]
                max_cv = max(max(curr_vals or [1]),max(prev_vals or [1]))
                fig_compare = go.Figure([
                    go.Bar(name=tanggal,x=ch_names,y=curr_vals,
                           marker_color="#2563eb",
                           text=[f"{v:,.0f}" for v in curr_vals],
                           textposition="outside",textfont=dict(size=9)),
                    go.Bar(name=tanggal_prev,x=ch_names,y=prev_vals,
                           marker_color="#94a3b8",
                           text=[f"{v:,.0f}" for v in prev_vals],
                           textposition="outside",textfont=dict(size=9)),
                ])
                fig_compare.update_layout(
                    barmode="group",plot_bgcolor="white",paper_bgcolor="white",
                    margin=dict(l=10,r=10,t=30,b=80),
                    xaxis=dict(tickfont=dict(size=9),tickangle=-35,automargin=True),
                    yaxis=dict(title="Watch Hour",tickfont=dict(size=10),
                               showgrid=True,gridcolor="#f1f5f9",range=[0,max_cv*1.22]),
                    legend=dict(orientation="h",y=1.12,font=dict(size=10)),
                    height=360,
                )

        # Chart 4: CAGR bar
        fig_cagr = None
        if "growth_cagr" in df_top.columns and df_top["growth_cagr"].notna().any():
            df_c = df_top.copy()
            df_c["cagr_pct"] = df_c["growth_cagr"].apply(
                lambda v: float(v)*100 if pd.notna(v) and abs(float(v))<=1
                else float(v) if pd.notna(v) else 0)
            df_c = df_c.sort_values("cagr_pct",ascending=True)
            max_c = max(abs(df_c["cagr_pct"].max()),abs(df_c["cagr_pct"].min()),0.01)
            fig_cagr = go.Figure(go.Bar(
                y=df_c["channel_name"],x=df_c["cagr_pct"],orientation="h",
                marker_color=df_c["cagr_pct"].apply(
                    lambda v:"#16a34a" if v>=0 else "#dc2626"),
                text=df_c["cagr_pct"].apply(lambda v:f"{v:.2f}%"),
                textposition="outside",textfont=dict(size=10),
            ))
            fig_cagr.add_vline(x=0,line_dash="dash",line_color="#94a3b8",line_width=1)
            fig_cagr.update_layout(
                plot_bgcolor="white",paper_bgcolor="white",
                margin=dict(l=10,r=70,t=10,b=20),
                xaxis=dict(title="CAGR (%)",tickfont=dict(size=10),
                           showgrid=True,gridcolor="#f1f5f9",automargin=True,
                           range=[-(max_c*1.3),(max_c*1.3)]),
                yaxis=dict(tickfont=dict(size=11),automargin=True),
                bargap=0.28,height=h,
            )

        # Chart 5: Treemap (no genre filter only)
        fig_tree = None

        if not genre:

            df_tree = df_all[
                (df_all["tanggal"] == tanggal) &
                (df_all["tahun"] == tahun)
            ].copy()

            df_tree["watch_hour"] = pd.to_numeric(
                df_tree["watch_hour"],
                errors="coerce"
            ).fillna(0)

            if not df_tree.empty:

                # Aggregate data
                df_tree_g = (
                    df_tree
                    .groupby(["genre","channel_name"])["watch_hour"]
                    .sum()
                    .reset_index()
                    .sort_values("watch_hour", ascending=False)
                )

                # Genre totals
                genre_totals = (
                    df_tree_g
                    .groupby("genre")["watch_hour"]
                    .sum()
                    .reset_index()
                )

                # Parent nodes
                genre_totals["channel_name"] = genre_totals["genre"]
                genre_totals["_parent"] = ""

                # Child nodes
                df_tree_g["_parent"] = df_tree_g["genre"]

                labels = (
                    genre_totals["genre"].tolist() +
                    df_tree_g["channel_name"].tolist()
                )

                parents = (
                    genre_totals["_parent"].tolist() +
                    df_tree_g["_parent"].tolist()
                )

                values = (
                    genre_totals["watch_hour"].tolist() +
                    df_tree_g["watch_hour"].tolist()
                )

                # Better text visibility
                texts = []

                # Genre text
                for _, row in genre_totals.iterrows():
                    texts.append(
                        f"<b>{row['genre']}</b><br>"
                        f"Watch Hour: {row['watch_hour']:,.0f}"
                    )

                # Channel text
                for _, row in df_tree_g.iterrows():

                    if row["watch_hour"] >= 500:
                        txt = (
                            f"{row['channel_name']}<br>"
                            f"{row['watch_hour']:,.0f}"
                        )
                    else:
                        txt = row["channel_name"]

                    texts.append(txt)

                fig_tree = go.Figure(go.Treemap(

                    labels=labels,
                    parents=parents,
                    values=values,

                    branchvalues="total",

                    text=texts,
                    textinfo="text",

                    textfont=dict(
                        size=13,
                        family="Inter, sans-serif",
                    ),

                    marker=dict(

                        colors=values,

                        colorscale=[
                            [0.0, "#dbeafe"],
                            [0.25, "#93c5fd"],
                            [0.5, "#60a5fa"],
                            [0.75, "#2563eb"],
                            [1.0, "#1e3a8a"],
                        ],

                        line=dict(
                            width=2,
                            color="white",
                        ),

                        pad=dict(
                            t=4,
                            l=4,
                            r=4,
                            b=4,
                        ),

                        showscale=True,

                        colorbar=dict(
                            title="WH",
                            thickness=10,
                            outlinewidth=0,
                        ),
                    ),

                    hovertemplate=(
                        "<b>%{label}</b><br>"
                        "Watch Hour: %{value:,.0f}"
                        "<extra></extra>"
                    ),

                    tiling=dict(
                        packing="squarify"
                    ),

                    pathbar=dict(
                        visible=False
                    ),
                ))

                fig_tree.update_layout(

                    margin=dict(
                        l=6,
                        r=6,
                        t=8,
                        b=6,
                    ),

                    paper_bgcolor="white",

                    height=500,

                    uniformtext=dict(
                        minsize=10,
                        mode="hide",
                    ),

                    font=dict(
                        family="Inter, sans-serif",
                        color="#1e293b",
                    ),
                )
                
                
        # Table
        rows=[]
        for i,row in df_top.iterrows():
            sp = row.get("share_pct",0)
            try: sp_d = f"{float(sp)*100:.3f}%" if float(sp)<1 else f"{float(sp):.2f}%"
            except: sp_d = "—"
            rows.append(html.Tr(style={"background":"#f8fafc" if i%2==0 else "#fff"},children=[
                html.Td(str(int(float(row.get("rank",0)))) if row.get("rank") else "—",
                        style={"textAlign":"center","color":"#94a3b8"}),
                html.Td(html.Span("█",style={"color":PALETTE[i%len(PALETTE)],"fontSize":"15px"}),
                        style={"textAlign":"center"}),
                html.Td(row.get("channel_name",""),style={"fontWeight":"500"}),
                html.Td(row.get("genre",""),style={"color":"#475569"}),
                html.Td(f"{float(row.get('watch_hour',0)):,.1f}",style={"textAlign":"right"}),
                html.Td(sp_d,style={"textAlign":"center"}),
                html.Td(_badge_cagr(row.get("growth_cagr")),style={"textAlign":"center"}),
            ]))

        # Build final layout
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

        cards.append(html.Div(className="chart-grid-2",children=[
            html.Div(className="chart-card",children=[
                html.Div(className="chart-card-header",children=[
                    html.Div([html.Div(f"Top {top_n} Channel — Watch Hour"
                                       + (f" ({genre})" if genre else ""),
                                       className="chart-card-title"),
                              html.Div("Diurutkan berdasarkan total watch hours",
                                       className="chart-card-subtitle")])]),
                dcc.Graph(figure=fig_bar,config={"displayModeBar":False},
                          style={"height":f"{h}px"},responsive=True),
            ]),
            html.Div(className="chart-card",children=[
                html.Div(className="chart-card-header",children=[
                    html.Div([html.Div("Share (%) antar Channel",className="chart-card-title"),
                              html.Div("Proporsi watch hour",className="chart-card-subtitle")])]),
                dcc.Graph(figure=fig_donut,config={"displayModeBar":False},
                          style={"height":f"{h}px"},responsive=True),
            ]),
        ]))

        if fig_cagr:
            cards.append(html.Div(className="chart-card",children=[
                html.Div(className="chart-card-header",children=[
                    html.Div([html.Div("CAGR per Channel",className="chart-card-title"),
                              html.Div("Growth jangka panjang · 🟢 positif 🔴 negatif",
                                       className="chart-card-subtitle")])]),
                dcc.Graph(figure=fig_cagr,config={"displayModeBar":False},
                          style={"height":f"{h}px"},responsive=True),
            ]))

        if fig_tree:
            cards.append(html.Div(className="chart-card",children=[
                html.Div(className="chart-card-header",children=[
                    html.Div([html.Div("Treemap Watch Hour — Semua Genre",
                                       className="chart-card-title"),
                              html.Div("Klik kotak untuk zoom · ukuran = watch hour",
                                       className="chart-card-subtitle")])]),
                dcc.Graph(figure=fig_tree,config={"displayModeBar":True},
                          style={"height":"440px"},responsive=True),
            ]))

        cards.append(html.Div(className="chart-card",children=[
            html.Div(className="chart-card-header",children=[
                html.Div("Detail Tabel Channel by Genre",className="chart-card-title")]),
            html.Table([
                html.Thead(html.Tr([html.Th(h2,style={"textAlign":"center"
                           if h2 not in ["Channel","Genre"] else "left"})
                           for h2 in ["Rank","","Channel","Genre",
                                      "Watch Hour","Share (%)","CAGR"]])),
                html.Tbody(rows),
            ]),
        ]))

        return html.Div(cards), tanggal, insight_block
