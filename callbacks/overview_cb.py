"""callbacks/overview_cb.py - 2 periode terbaru, top channel dari periode terbaru"""
import pandas as pd
import plotly.graph_objects as go
from utils.db import load, get_latest_period
from utils.type_fix import fix_types
from utils.date_utils import get_sorted_periods, get_latest_two_periods, sort_df_by_period
from layouts.overview import build_overview

PALETTE = ["#2563eb","#c026d3","#16a34a","#d97706","#dc2626",
           "#0891b2","#7c3aed","#db2777","#059669","#ea580c"]
FILL = {"#2563eb":"rgba(37,99,235,0.09)","#c026d3":"rgba(192,38,211,0.09)"}


def _line(df, y_col, color, y_title):
    if df.empty or y_col not in df.columns: return go.Figure()
    df = df.copy()
    df = sort_df_by_period(df, ascending=True)
    df["label"] = df["tanggal"].astype(str)
    fig = go.Figure(go.Scatter(
        x=df["label"], y=df[y_col].apply(float),
        mode="lines+markers",
        line=dict(color=color, width=2.5),
        marker=dict(size=8, color=color),
        fill="tozeroy",
        fillcolor=FILL.get(color,"rgba(37,99,235,0.09)"),
        hovertemplate="%{x}<br><b>%{y:,.0f}</b><extra></extra>",
    ))
    fig.update_layout(
        plot_bgcolor="white", paper_bgcolor="white",
        margin=dict(l=50, r=20, t=10, b=60),
        xaxis=dict(tickfont=dict(size=11), showgrid=False,
                   tickangle=0, automargin=True),
        yaxis=dict(tickfont=dict(size=10), showgrid=True,
                   gridcolor="#f1f5f9", title=y_title, automargin=True),
        hovermode="x unified", showlegend=False,
    )
    return fig


def _genre_bar(df):
    if df.empty: return go.Figure()
    df = df.copy()
    df["watch_hour"] = pd.to_numeric(df["watch_hour"], errors="coerce").fillna(0)
    df["share"] = df["watch_hour"] / df["watch_hour"].sum() * 100
    df = df.sort_values("watch_hour", ascending=True)
    n = len(df)
    max_s = float(df["share"].max()) if not df.empty else 1
    fig = go.Figure(go.Bar(
        y=df["genre"], x=df["share"], orientation="h",
        marker_color=[PALETTE[i%len(PALETTE)] for i in range(n)],
        text=df["share"].apply(lambda v: f"{float(v):.1f}%"),
        textposition="outside", textfont=dict(size=11),
    ))
    fig.update_layout(
        plot_bgcolor="white", paper_bgcolor="white",
        margin=dict(l=10, r=80, t=10, b=10),
        xaxis=dict(title="Share (%)", tickfont=dict(size=10),
                   showgrid=True, gridcolor="#f1f5f9", automargin=True,
                   range=[0, max_s*1.22]),
        yaxis=dict(tickfont=dict(size=12), automargin=True),
        bargap=0.28, height=max(280, n*44+60),
    )
    return fig


def render_overview_content():

    df_genre_all    = fix_types(load("by_genre"))
    df_channel_all  = fix_types(load("by_channel"))
    df_general_all  = fix_types(load("general_overview"))   # ← TAMBAHAN BARU

    latest_str, prev_str = get_latest_two_periods("by_genre")
    if latest_str is None:
        return build_overview()

    def split_period(p):
        parts = p.rsplit(" ", 1)
        return parts[0].strip(), int(parts[1])

    tanggal, tahun = split_period(latest_str)
    period_label   = f"{tanggal} {tahun}"

    # Latest period data
    df_lat_g = df_genre_all[
        (df_genre_all["tanggal"]==tanggal) & (df_genre_all["tahun"]==tahun)
    ]
    df_lat_c = df_channel_all[
        (df_channel_all["tanggal"]==tanggal) & (df_channel_all["tahun"]==tahun)
    ]

    # Previous period
    df_prev_g = pd.DataFrame()
    if prev_str:
        pt, py = split_period(prev_str)
        df_prev_g = df_genre_all[
            (df_genre_all["tanggal"]==pt) & (df_genre_all["tahun"]==py)
        ]

    # Trend: only 2 latest periods
    periods_all = get_sorted_periods("by_genre", ascending=False)
    last_two    = periods_all[:2]

    def filter_last_two(df):
        masks = []
        for p in last_two:
            pt2, py2 = split_period(p)
            masks.append((df["tanggal"]==pt2) & (df["tahun"]==py2))
        if not masks: return df.head(0)
        import functools, operator
        return df[functools.reduce(operator.or_, masks)]

    df_wh_trend = filter_last_two(
        df_genre_all.groupby(["tanggal","tahun"])["watch_hour"]
        .sum().reset_index()
    )

    # ── View Count trend dari General Overview ──────────────────────────
    # HAPUS blok lama (by_channel groupby view_count), ganti dengan ini:
    df_vc_trend = pd.DataFrame()
    if not df_general_all.empty and "tanggal" in df_general_all.columns:
        from utils.date_utils import sort_df_by_period
        df_gen_sorted = sort_df_by_period(df_general_all, ascending=True)
        df_vc_exact = filter_last_two(df_gen_sorted)
        if len(df_vc_exact) >= 2:
            df_vc_trend = df_vc_exact
        else:
            df_vc_trend = df_gen_sorted.tail(2).reset_index(drop=True)

    # ── KPI Watch Hour ──────────────────────────────────────────────────
    total_wh = float(df_lat_g["watch_hour"].sum()) if not df_lat_g.empty else 0
    prev_wh  = float(df_prev_g["watch_hour"].sum()) if not df_prev_g.empty else None

    if prev_wh and prev_wh > 0:
        dp = (total_wh - prev_wh) / prev_wh * 100
        wh_delta = f"{abs(dp):.1f}% vs minggu lalu"
        wh_dir   = "up" if dp >= 0 else "down"
    else:
        wh_delta, wh_dir = "Periode pertama", "neutral"

    # ── KPI View Count dari General Overview ───────────────────────────
    total_vc_val = None
    prev_vc_val  = None

    if not df_general_all.empty:
        from utils.date_utils import sort_df_by_period
        df_gen_sorted = sort_df_by_period(df_general_all, ascending=True)

        # Exact match periode terbaru
        df_lat_ov = df_gen_sorted[
            (df_gen_sorted["tanggal"] == tanggal) & (df_gen_sorted["tahun"] == tahun)
        ]
        if not df_lat_ov.empty:
            total_vc_val = float(df_lat_ov["view_count"].iloc[0])
        elif len(df_gen_sorted) >= 1:
            # Fallback: pakai baris terakhir yang ada di DB
            total_vc_val = float(df_gen_sorted["view_count"].iloc[-1])

    if prev_str:
        pt, py = split_period(prev_str)
        df_prev_ov = df_gen_sorted[
            (df_gen_sorted["tanggal"] == pt) & (df_gen_sorted["tahun"] == py)
        ]
        if not df_prev_ov.empty:
            prev_vc_val = float(df_prev_ov["view_count"].iloc[0])
        elif len(df_gen_sorted) >= 2:
            # Fallback: pakai baris kedua dari terakhir
            prev_vc_val = float(df_gen_sorted["view_count"].iloc[-2])

    if total_vc_val is not None and prev_vc_val and prev_vc_val > 0:
        dp_vc    = (total_vc_val - prev_vc_val) / prev_vc_val * 100
        vc_delta = f"{abs(dp_vc):.1f}% vs minggu lalu"
        vc_dir   = "up" if dp_vc >= 0 else "down"
    else:
        vc_delta = "periode ini"
        vc_dir   = "neutral"

    total_vc = f"{total_vc_val:,.0f}" if total_vc_val is not None else "—"

    # ── Top Channel ─────────────────────────────────────────────────────
    top_ch = "—"
    if not df_lat_c.empty and "rank" in df_lat_c.columns:
        df_lat_c_sorted = df_lat_c.copy()
        df_lat_c_sorted["rank"] = pd.to_numeric(df_lat_c_sorted["rank"], errors="coerce")
        df_lat_c_sorted = df_lat_c_sorted.dropna(subset=["rank"])
        if not df_lat_c_sorted.empty:
            top_ch = df_lat_c_sorted.nsmallest(1,"rank").iloc[0]["channel_name"]
    elif not df_lat_c.empty:
        top_ch = df_lat_c.nlargest(1,"watch_hour").iloc[0]["channel_name"]

    n_ch = int(df_lat_c["channel_name"].nunique()) if not df_lat_c.empty else 0

    # ── Insights ────────────────────────────────────────────────────────
    insight_lines = []
    if prev_wh and prev_wh > 0:
        dp2   = (total_wh - prev_wh) / prev_wh * 100
        arrow = "📈" if dp2>=0 else "📉"
        insight_lines.append(
            f"{arrow} Watch hour minggu ini **{total_wh:,.0f} jam** — "
            f"{'naik' if dp2>=0 else 'turun'} **{abs(dp2):.1f}%** "
            f"vs minggu lalu ({prev_wh:,.0f} jam)."
        )
    if not df_lat_g.empty:
        top_g = df_lat_g.nlargest(1,"watch_hour").iloc[0]
        insight_lines.append(
            f"🏆 Genre tertinggi: **{top_g['genre']}** "
            f"({float(top_g['watch_hour']):,.0f} jam)."
        )
    if top_ch != "—":
        insight_lines.append(
            f"📺 Channel #1: **{top_ch}** dari **{n_ch}** channel aktif."
        )

    # ── Return ───────────────────────────────────────────────────────────
    return build_overview(
        total_wh      = f"{total_wh:,.0f}",
        total_vc      = total_vc,                          # ← pakai variabel baru
        wh_delta      = wh_delta,
        vc_delta      = vc_delta,                          # ← pakai variabel baru
        wh_dir        = wh_dir,
        vc_dir        = vc_dir,                            # ← pakai variabel baru
        top_channel   = top_ch,
        n_channels    = str(n_ch),
        period        = period_label,
        fig_wh        = _line(df_wh_trend, "watch_hour", "#2563eb", "Watch Hour"),
        fig_vc        = _line(df_vc_trend, "view_count", "#c026d3", "View Count")
                        if not df_vc_trend.empty else None,
        fig_genre     = _genre_bar(df_lat_g),
        insight_lines = insight_lines,
    )