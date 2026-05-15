"""layouts/sidebar.py"""
from dash import html

NAV_ITEMS = [
    ("overview",          "📊", "Overview"),
    ("genre",             "🎭", "Genre Performance"),
    ("channel",           "📺", "Top & Bottom Channel"),
    ("channel_per_genre", "🔍", "Channel by Genre"),
    ("inhouse",           "🏠", "In-House Channel"),
    ("primetime",         "⭐", "Prime Time"),
    ("historical",        "📈", "Historical Trend"),
    ("upload",            "⬆️",  "Upload Data"),
]


def build_sidebar(active_page="overview"):
    nav_links = []
    for page_id, icon, label in NAV_ITEMS:
        nav_links.append(
            html.Button(
                children=[html.Span(icon, className="nav-icon"), html.Span(label)],
                id={"type":"nav-btn","index":page_id},
                className=f"nav-link {'active' if page_id==active_page else ''}",
                n_clicks=0,
            )
        )
    return html.Div(id="sidebar", children=[
        html.Div(className="sidebar-logo-wrap", children=[
            html.Img(src="/assets/logo_white.png", alt="Transvision",
                     style={"width":"150px","height":"auto",
                            "display":"block","objectFit":"contain"}),
        ]),
        html.Div("✦ Xstream Dashboard", className="sidebar-badge"),
        html.Div(id="sidebar-nav", children=[
            html.Div("Analytics", className="nav-label"),
            *nav_links[:7],
            html.Div("Data", className="nav-label"),
            nav_links[7],
        ]),
        html.Div(id="sidebar-footer", children=[
            html.Div("Internal Transvision", style={"fontWeight":"500"}),
            html.Div("All Rights Reserved"),
            html.Div(
                style={"borderTop":"1px solid rgba(255,255,255,.1)",
                       "marginTop":"6px","paddingTop":"6px",
                       "color":"rgba(255,255,255,.4)","fontSize":"10px"},
                children="Intern Business Statistic · ITS 2026"
            ),
        ]),
    ])
