"""layouts/overview.py"""
from dash import html, dcc
import plotly.graph_objects as go


def _empty():
    fig = go.Figure()
    fig.add_annotation(text="Belum ada data — upload Excel",
                       xref="paper", yref="paper", x=.5, y=.5,
                       showarrow=False, font=dict(size=12, color="#94a3b8"))
    fig.update_layout(plot_bgcolor="white", paper_bgcolor="white",
                      xaxis=dict(visible=False), yaxis=dict(visible=False),
                      margin=dict(l=20,r=20,t=20,b=20))
    return fig


def kpi_card(label, value, delta, direction="neutral", icon="📊"):
    return html.Div(className="kpi-card", children=[
        html.Span(icon, className="kpi-icon"),
        html.Div(label, className="kpi-label"),
        html.Div(value, className="kpi-value"),
        html.Span(
            f"{'▲' if direction=='up' else '▼' if direction=='down' else '–'} {delta}",
            className=f"kpi-delta {direction}",
        ),
    ])


def build_overview(total_wh="—", total_vc="—", wh_delta="—", vc_delta="—",
                   wh_dir="neutral", vc_dir="neutral", top_channel="—",
                   n_channels="—", period="Belum ada data",
                   fig_wh=None, fig_vc=None, fig_genre=None,
                   insight_lines=None):

    insight_block = []
    if insight_lines:
        insight_block = [html.Div(className="insight-box", children=[
            html.Div("💡 Insight Periode Ini", style={
                "fontWeight":"700","fontSize":"12px",
                "color":"#1a2744","marginBottom":"8px",
                "textTransform":"uppercase","letterSpacing":".5px"}),
            *[dcc.Markdown(l, style={"marginBottom":"4px","fontSize":"12.5px",
                                      "color":"#1a2744","lineHeight":"1.5"})
              for l in insight_lines if l],
        ])]

    return html.Div([
        html.Div(className="section-header", children=[
            html.H2("Overview"),
            html.Div(className="section-line"),
            html.Span(period, className="period-chip"),
        ]),
        *insight_block,
        html.Div(className="kpi-grid", children=[
            kpi_card("Total Watch Hour", total_wh, wh_delta, wh_dir,    "⏱️"),
            kpi_card("Total View Count", total_vc, vc_delta, vc_dir,    "👁️"),
            kpi_card("Top Channel",  top_channel,  "Rank #1", "neutral","🏆"),
            kpi_card("Active Channels", n_channels,"channels","neutral","📺"),
        ]),
        html.Div(className="chart-grid-2", children=[
            html.Div(className="chart-card", children=[
                html.Div(className="chart-card-header", children=[
                    html.Div([
                        html.Div("Watch Hour Trend", className="chart-card-title"),
                        html.Div("2 periode terbaru (minggu ini vs minggu lalu)",
                                 className="chart-card-subtitle"),
                    ]),
                ]),
                dcc.Graph(figure=fig_wh or _empty(),
                          config={"displayModeBar":False},
                          style={"height":"260px"}, responsive=True),
            ]),
            html.Div(className="chart-card", children=[
                html.Div(className="chart-card-header", children=[
                    html.Div([
                        html.Div("View Count Trend", className="chart-card-title"),
                        html.Div("2 periode terbaru",
                                 className="chart-card-subtitle"),
                    ]),
                ]),
                dcc.Graph(figure=fig_vc or _empty(),
                          config={"displayModeBar":False},
                          style={"height":"260px"}, responsive=True),
            ]),
        ]),
        html.Div(className="chart-card", children=[
            html.Div(className="chart-card-header", children=[
                html.Div([
                    html.Div("Genre Share — Watch Hour", className="chart-card-title"),
                    html.Div("% share watch hours by genre (periode terbaru)",
                             className="chart-card-subtitle"),
                ]),
            ]),
            dcc.Graph(figure=fig_genre or _empty(),
                      config={"displayModeBar":False},
                      style={"height":"320px"}, responsive=True),
        ]),
    ])
