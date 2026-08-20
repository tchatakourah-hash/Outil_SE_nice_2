"""
APP.PY - ALERTO (version Dash)
=================================
Dashboard SaaS : navbar + sidebar + KPI + jauge de santé + carte interactive
+ diagnostic IA + carnet d'apprentissage + rapport bailleur.

Lancer en local : python app.py
"""

import os
from datetime import date

import dash
from dash import dcc, html, Input, Output, State, MATCH, ALL, ctx
import plotly.graph_objects as go
import pandas as pd

from config import (PROJECT_NAME, PROJECT_TAGLINE, PROJECT_OWNER, ACCENT_COLOR,
                     INDICATORS, PROJECT_ABOUT, MAP_LOCATIONS, DOCUMENTS)
from data import generate_simulated_data, evaluate_indicator
import ai_engine
import learning_log
from report_builder import build_donor_report

ADMIN_PASSWORD = os.environ.get("ADMIN_PASSWORD", "")

STATUS_LABEL = {"ok": "Sous contrôle", "attention": "À surveiller", "critique": "Critique"}

TABS = [
    ("overview", "🏠", "Vue d'ensemble"),
    ("indicators", "📊", "Indicateurs"),
    ("alerts", "🔔", "Alertes"),
    ("about", "ℹ️", "À propos du projet"),
    ("ai", "🤖", "Diagnostic IA"),
    ("carnet", "📓", "Carnet d'apprentissage"),
    ("report", "📄", "Rapport bailleur"),
]
ADMIN_TABS = {"ai", "carnet", "report"}

THEMES = {
    "dark": {"bg": "#0F1420", "surface": "#161C2C", "border": "#232A3D",
              "text": "#E9EBF2", "text_muted": "#9AA4B8", "accent": ACCENT_COLOR,
              "warn": "#F2B84B", "danger": "#E4572E", "mapbox": "carto-darkmatter"},
    "light": {"bg": "#FFFFFF", "surface": "#FFFFFF", "border": "#ECEDF2",
               "text": "#1A2233", "text_muted": "#69728A", "accent": "#2F6FED",
               "warn": "#B97A1C", "danger": "#C23F1D", "mapbox": "open-street-map"},
}


def get_results():
    raw = generate_simulated_data(weeks=10)
    return [evaluate_indicator(ind, raw[ind["id"]]) for ind in INDICATORS]


# =============================================================================
# COMPOSANTS RÉUTILISABLES
# =============================================================================

def status_badge(status):
    return html.Span(STATUS_LABEL[status], className=f"badge {status}")


def kpi_card(label, value, delta_text=None, delta_class="ok", icon="📊", icon_color="c-green"):
    header = html.Div([
        html.Div(icon, className=f"kpi-icon {icon_color}"),
        html.Span(label, className="kpi-card-label"),
    ], className="kpi-card-header")
    children = [header, html.Div(value, className="kpi-value")]
    if delta_text:
        children.append(html.Span(delta_text, className=f"kpi-delta {delta_class}"))
    return html.Div(children, className="kpi-card")


def apply_plotly_theme(fig, theme_name):
    t = THEMES[theme_name]
    fig.update_layout(
        paper_bgcolor=t["surface"],
        plot_bgcolor=t["surface"],
        font=dict(color=t["text"], family="Work Sans, sans-serif"),
        margin=dict(l=10, r=10, t=30, b=10),
    )
    return fig


def hex_to_rgba(hex_color, alpha=0.15):
    hex_color = hex_color.lstrip("#")
    r, g, b = int(hex_color[0:2], 16), int(hex_color[2:4], 16), int(hex_color[4:6], 16)
    return f"rgba({r},{g},{b},{alpha})"


def build_health_donut(results, theme_name):
    """Anneau coloré (donut) avec légende — comme le donut 'Ventes par Type de
    Service' de la référence — plutôt qu'une jauge à cadran."""
    t = THEMES[theme_name]
    n_ok = sum(1 for r in results if r["status"] == "ok")
    n_attention = sum(1 for r in results if r["status"] == "attention")
    n_critique = sum(1 for r in results if r["status"] == "critique")
    total = len(results)
    labels = ["Sous contrôle", "À surveiller", "Critique"]
    values = [n_ok, n_attention, n_critique]
    colors = [t["accent"], t["warn"], t["danger"]]
    health_pct = round(100 * n_ok / total)

    fig = go.Figure(go.Pie(
        labels=labels, values=values, hole=0.68,
        marker=dict(colors=colors, line=dict(color=t["surface"], width=3)),
        textinfo="none", sort=False,
        hovertemplate="%{label}: %{value}<extra></extra>",
    ))
    fig.add_annotation(text=f"{health_pct}%", x=0.5, y=0.54, showarrow=False,
                         font=dict(size=30, family="Inter", color=t["text"], weight=700))
    fig.add_annotation(text="Santé du projet", x=0.5, y=0.40, showarrow=False,
                         font=dict(size=11, family="Inter", color=t["text_muted"]))
    fig.update_layout(height=230, showlegend=True,
                        legend=dict(orientation="v", x=1.05, y=0.5, yanchor="middle",
                                     font=dict(family="Inter", size=12, color=t["text"])))
    return apply_plotly_theme(fig, theme_name)


def pick_focus_indicator(results):
    for status in ("critique", "attention"):
        for r in results:
            if r["status"] == status:
                return r
    return results[0]


def build_trend_figure(result, ind_config, theme_name):
    """Courbe simple avec valeurs affichées au-dessus des points — comme
    'Tendances des Ventes dans le Temps' de la référence — sans remplissage."""
    t = THEMES[theme_name]
    df = pd.DataFrame(result["series"])
    fig = go.Figure()
    fig.add_trace(go.Scatter(
        x=df["date"], y=df["value"], mode="lines+markers+text",
        line=dict(color=t["accent"], width=2.5, shape="spline"),
        marker=dict(size=6, color=t["accent"]),
        text=[f"{v:,.0f}" for v in df["value"]],
        textposition="top center",
        textfont=dict(size=10, family="Inter", color=t["text_muted"]),
        name=result["name"],
    ))
    fig.add_hline(y=ind_config["critical_level"], line_dash="dot", line_color=t["danger"],
                   annotation_text="seuil critique", annotation_position="bottom left",
                   annotation_font_color=t["danger"])
    fig.add_hline(y=ind_config["target"], line_dash="dot", line_color=t["text_muted"],
                   annotation_text="cible", annotation_position="top left",
                   annotation_font_color=t["text_muted"])
    fig.update_layout(height=280, showlegend=False,
                        xaxis=dict(gridcolor=t["border"]),
                        yaxis=dict(gridcolor=t["border"], rangemode="tozero"))
    return apply_plotly_theme(fig, theme_name)


def build_map_figure(theme_name):
    t = THEMES[theme_name]
    lats = [p["lat"] for p in MAP_LOCATIONS]
    lons = [p["lon"] for p in MAP_LOCATIONS]
    fig = go.Figure(go.Scattermapbox(
        lat=lats, lon=lons,
        mode="markers",
        marker=dict(size=14, color=t["accent"]),
        text=[p["name"] for p in MAP_LOCATIONS],
        hovertext=[f"{p['name']}<br>{p['description']}" for p in MAP_LOCATIONS],
        hoverinfo="text",
    ))
    fig.update_layout(
        mapbox=dict(style=t["mapbox"], center=dict(lat=sum(lats) / len(lats), lon=sum(lons) / len(lons)), zoom=7),
        height=340, margin=dict(l=0, r=0, t=0, b=0),
        paper_bgcolor=t["surface"],
    )
    return fig


def indicators_table(results):
    rows = []
    for r in results:
        rows.append(html.Tr([
            html.Td(r["name"]),
            html.Td(f"{r['current']} {r['unit']}", style={"fontFamily": "Inter", "fontWeight": 500}),
            html.Td(f"{r['target']} {r['unit']}", style={"fontFamily": "Inter", "fontWeight": 500}),
            html.Td(f"{r['trend_per_week']:+} {r['unit']}/sem", style={"fontFamily": "Inter", "fontWeight": 500}),
            html.Td(status_badge(r["status"])),
        ]))
    header = html.Tr([html.Th(h) for h in ["Indicateur", "Valeur actuelle", "Cible", "Tendance", "Statut"]])
    return html.Table([html.Thead(header), html.Tbody(rows)], className="data-table")


# =============================================================================
# CONTENU DES ONGLETS
# =============================================================================

def render_overview(results, theme_name):
    n_critique = sum(1 for r in results if r["status"] == "critique")
    n_attention = sum(1 for r in results if r["status"] == "attention")
    n_ok = sum(1 for r in results if r["status"] == "ok")
    days_values = [r["days_to_critical"] for r in results if r["days_to_critical"] is not None]
    next_alert = f"{min(days_values)} j" if days_values else "—"

    focus = pick_focus_indicator(results)
    focus_config = next(i for i in INDICATORS if i["id"] == focus["id"])

    return html.Div([
        html.Div([
            kpi_card("Indicateurs suivis", str(len(results)), icon="📋", icon_color="c-blue"),
            kpi_card("Alertes actives", str(n_critique + n_attention),
                      f"{n_critique} critique(s)" if n_critique else "aucune critique",
                      "danger" if n_critique else "warn" if n_attention else "ok",
                      icon="🔔", icon_color="c-amber"),
            kpi_card("Sous contrôle", str(n_ok), f"sur {len(results)} indicateurs", "ok",
                      icon="✅", icon_color="c-green"),
            kpi_card("Prochaine échéance", next_alert,
                      "avant seuil critique" if days_values else "aucun risque détecté",
                      "warn" if days_values else "ok",
                      icon="⏳", icon_color="c-purple"),
        ], className="kpi-row"),

        html.Div([
            html.Div([
                html.Div("Santé du projet", className="card-title"),
                dcc.Graph(figure=build_health_donut(results, theme_name), config={"displayModeBar": False}),
            ], className="card"),
            html.Div([
                html.Div(f"Tendance — {focus['name']}", className="card-title"),
                dcc.Graph(figure=build_trend_figure(focus, focus_config, theme_name), config={"displayModeBar": False}),
            ], className="card"),
        ], className="grid-2"),

        html.Div([
            html.Div("Tous les indicateurs", className="card-title"),
            indicators_table(results),
        ], className="card"),
    ])


def render_indicators(results, theme_name):
    options = [{"label": r["name"], "value": r["id"]} for r in results]
    default_id = pick_focus_indicator(results)["id"]
    return html.Div([
        html.Div([
            html.Div("Sélectionner un indicateur", className="card-title"),
            dcc.Dropdown(id="indicator-select", options=options, value=default_id, clearable=False),
        ], className="card"),
        html.Div(id="indicator-detail-container"),
    ])


def render_indicator_detail(indicator_id, results, theme_name):
    result = next(r for r in results if r["id"] == indicator_id)
    ind_config = next(i for i in INDICATORS if i["id"] == indicator_id)
    return html.Div([
        html.Div([
            kpi_card("Valeur actuelle", f"{result['current']} {result['unit']}", icon="📌", icon_color="c-blue"),
            kpi_card("Cible", f"{result['target']} {result['unit']}", icon="🎯", icon_color="c-green"),
            kpi_card("Tendance", f"{result['trend_per_week']:+} {result['unit']}/sem", icon="📈", icon_color="c-purple"),
            kpi_card("Statut", STATUS_LABEL[result["status"]],
                      delta_class=result["status"] if result["status"] != "ok" else "ok",
                      icon="🚦", icon_color={"ok": "c-green", "attention": "c-amber", "critique": "c-red"}[result["status"]]),
        ], className="kpi-row"),
        html.Div([
            html.Div("Évolution sur 10 semaines", className="card-title"),
            dcc.Graph(figure=build_trend_figure(result, ind_config, theme_name), config={"displayModeBar": False}),
        ], className="card"),
    ])


def render_alerts(results):
    active = [r for r in results if r["status"] != "ok"]
    if not active:
        return html.Div([html.Div("✅ Aucune alerte active. Tous les indicateurs sont sous contrôle.", className="card")])
    cards = []
    for r in active:
        detail = f"Tendance : {r['trend_per_week']:+} {r['unit']}/semaine."
        if r["days_to_critical"] is not None:
            detail += f" Seuil critique atteint dans environ {r['days_to_critical']} jours au rythme actuel."
        elif r["status"] == "critique":
            detail += " Seuil critique déjà atteint ou dépassé."
        cards.append(html.Div([
            html.Div([html.Span(r["name"], style={"fontWeight": 600}), status_badge(r["status"])],
                       style={"display": "flex", "justifyContent": "space-between", "alignItems": "center", "marginBottom": "8px"}),
            html.Div(detail, style={"color": "var(--text-muted)", "fontSize": "13px"}),
        ], className="card"))
    return html.Div(cards)


def render_about(theme_name):
    about = PROJECT_ABOUT
    return html.Div([
        html.Div([
            html.Div("Contexte", className="card-title"),
            html.Div([html.P(about["context"])], className="about-section"),
        ], className="card"),
        html.Div([
            html.Div("Objectifs", className="card-title"),
            html.Div([
                html.H4("Objectif général"),
                html.P(about["general_objective"]),
                html.H4("Objectifs spécifiques", style={"marginTop": "14px"}),
                html.Ul([html.Li(o) for o in about["specific_objectives"]]),
            ], className="about-section"),
        ], className="card"),
        html.Div([
            html.Div("Bénéficiaires, partenaires & durée", className="card-title"),
            html.Div([
                html.H4("Bénéficiaires"), html.P(about["beneficiaries"]),
                html.H4("Partenaires", style={"marginTop": "14px"}), html.P(about["partners"]),
                html.H4("Durée", style={"marginTop": "14px"}), html.P(about["duration"]),
            ], className="about-section"),
        ], className="card"),
        html.Div([
            html.Div("Méthodologie de suivi", className="card-title"),
            html.Div([html.P(about["methodology"])], className="about-section"),
        ], className="card"),
        html.Div([
            html.Div("Zone d'intervention", className="card-title"),
            dcc.Graph(figure=build_map_figure(theme_name), config={"displayModeBar": False}),
        ], className="card"),
        html.Div([
            html.Div("Documents du projet", className="card-title"),
            html.Div([
                html.A([f"📄 {d['title']}"], href=d["url"], target="_blank", className="doc-link")
                for d in DOCUMENTS
            ]),
        ], className="card"),
    ])


def locked_panel(label):
    return html.Div([
        html.Div("🔒", style={"fontSize": "28px", "marginBottom": "10px"}),
        html.Div(f"{label} est réservé au responsable du suivi.", style={"marginBottom": "4px"}),
        html.Div("Connecte-toi avec le mot de passe admin dans la barre du haut.", style={"fontSize": "13px"}),
    ], className="locked-panel")


def render_ai(results, is_admin):
    if not is_admin:
        return locked_panel("Le diagnostic IA")
    to_diagnose = [r for r in results if r["status"] != "ok"]
    if not to_diagnose:
        return html.Div("✅ Aucun indicateur ne nécessite de diagnostic approfondi.", className="card")
    cards = []
    for r in to_diagnose:
        cards.append(html.Div([
            html.Div([html.Span(r["name"], style={"fontWeight": 600}), status_badge(r["status"])],
                       style={"display": "flex", "justifyContent": "space-between", "marginBottom": "10px"}),
            html.Button("Analyser avec l'IA", id={"type": "diag-btn", "index": r["id"]}, className="btn-secondary"),
            html.Div(id={"type": "diag-output", "index": r["id"]}, style={"marginTop": "12px", "fontSize": "13px", "lineHeight": "1.6"}),
        ], className="card"))
    return html.Div(cards)


def render_carnet(results, is_admin):
    if not is_admin:
        return locked_panel("Le carnet d'apprentissage")
    entries = learning_log.load_entries()
    if entries:
        rows = [html.Tr([html.Td(e["date"]), html.Td(e["indicator"]), html.Td(e["decision"]), html.Td(e["note"])])
                 for e in entries]
        table = html.Table([
            html.Thead(html.Tr([html.Th(h) for h in ["Date", "Indicateur", "Décision", "Leçon apprise"]])),
            html.Tbody(rows),
        ], className="data-table")
    else:
        table = html.Div("Aucune entrée pour l'instant.", style={"color": "var(--text-muted)"})

    return html.Div([
        html.Div([
            html.Div("Nouvelle entrée", className="card-title"),
            dcc.Dropdown(id="carnet-indicator", options=[{"label": r["name"], "value": r["name"]} for r in results],
                          placeholder="Indicateur concerné", style={"marginBottom": "10px"}),
            dcc.Input(id="carnet-decision", type="text", placeholder="Décision / action prise", style={"marginBottom": "10px"}),
            dcc.Textarea(id="carnet-note", placeholder="Ce qu'on en a appris", style={"marginBottom": "10px", "minHeight": "70px"}),
            html.Button("Enregistrer", id="carnet-submit", className="btn-primary"),
            html.Div(id="carnet-feedback", style={"marginTop": "8px", "fontSize": "13px", "color": "var(--accent)"}),
        ], className="card"),
        html.Div([
            html.Div([html.Div("Historique", className="card-title"),
                       html.Button("🤖 Résumer avec l'IA", id="carnet-ai-btn", className="btn-secondary")],
                      style={"display": "flex", "justifyContent": "space-between", "alignItems": "center"}),
            html.Div(id="carnet-table-container", children=table, style={"marginTop": "12px"}),
            html.Div(id="carnet-ai-output", style={"marginTop": "12px", "fontSize": "13px", "lineHeight": "1.6"}),
        ], className="card"),
    ])


def render_report(is_admin):
    if not is_admin:
        return locked_panel("Le rapport bailleur")
    return html.Div([
        html.Div([
            html.Div("Générer le rapport bailleur", className="card-title"),
            html.P("Document Word natif (texte et tableau modifiables) — prêt pour PAM, USAID, GIZ...",
                    style={"color": "var(--text-muted)", "fontSize": "13px"}),
            dcc.Checklist(id="report-ai-checkbox",
                           options=[{"label": " Inclure une synthèse rédigée par l'IA", "value": "ai"}],
                           value=[], style={"margin": "14px 0"}),
            html.Button("Générer le rapport (.docx)", id="report-generate-btn", className="btn-primary"),
            html.Div(id="report-feedback", style={"marginTop": "10px", "fontSize": "13px"}),
            dcc.Download(id="report-download"),
        ], className="card"),
    ])


TAB_RENDERERS = {
    "overview": lambda results, theme, is_admin: render_overview(results, theme),
    "indicators": lambda results, theme, is_admin: render_indicators(results, theme),
    "alerts": lambda results, theme, is_admin: render_alerts(results),
    "about": lambda results, theme, is_admin: render_about(theme),
    "ai": lambda results, theme, is_admin: render_ai(results, is_admin),
    "carnet": lambda results, theme, is_admin: render_carnet(results, is_admin),
    "report": lambda results, theme, is_admin: render_report(is_admin),
}


# =============================================================================
# LAYOUT
# =============================================================================

app = dash.Dash(__name__, title="ALERTO", suppress_callback_exceptions=True)
server = app.server  # nécessaire pour le déploiement (gunicorn)

sidebar_items = []
for tab_id, icon, label in TABS:
    sidebar_items.append(html.Div([html.Span(icon, style={"marginRight": "10px"}), label],
                                     id={"type": "nav-item", "index": tab_id}, className="nav-item"))

app.layout = html.Div([
    dcc.Store(id="theme-store", data="dark"),
    dcc.Store(id="active-tab-store", data="overview"),
    dcc.Store(id="is-admin-store", data=False),

    html.Div([
        html.Div([
            html.Div([html.Span("📡", className="dot"), " ALERTO"], className="navbar-brand"),
            html.Span(PROJECT_NAME, className="navbar-project"),
        ], style={"display": "flex", "alignItems": "center"}),
        html.Div([
            html.Div(id="admin-area", children=[
                dcc.Input(id="admin-password-input", type="password", placeholder="Mot de passe admin",
                            style={"width": "160px", "marginRight": "6px"}),
                html.Button("Connexion", id="admin-login-btn", className="btn-secondary"),
            ], style={"display": "flex", "alignItems": "center"}),
            html.Button("🌙", id="theme-toggle", className="icon-btn"),
        ], className="navbar-actions"),
    ], className="navbar"),

    html.Div([
        html.Div([
            html.Div("Navigation", className="sidebar-section-label"),
            *sidebar_items,
        ], className="sidebar"),
        html.Div(id="page-content", className="main-content"),
    ], className="app-shell"),
], id="root", **{"data-theme": "dark"})


# =============================================================================
# CALLBACKS
# =============================================================================

@app.callback(
    Output("theme-store", "data"),
    Output("theme-toggle", "children"),
    Input("theme-toggle", "n_clicks"),
    State("theme-store", "data"),
    prevent_initial_call=True,
)
def toggle_theme(n_clicks, current):
    new_theme = "light" if current == "dark" else "dark"
    icon = "☀️" if new_theme == "light" else "🌙"
    return new_theme, icon


@app.callback(Output("root", "data-theme"), Input("theme-store", "data"))
def apply_theme_attr(theme):
    return theme


@app.callback(
    Output("is-admin-store", "data"),
    Output("admin-area", "children"),
    Input("admin-login-btn", "n_clicks"),
    State("admin-password-input", "value"),
    State("is-admin-store", "data"),
    prevent_initial_call=True,
)
def admin_login(n_clicks, password, is_admin):
    if is_admin:
        return False, [
            dcc.Input(id="admin-password-input", type="password", placeholder="Mot de passe admin",
                        style={"width": "160px", "marginRight": "6px"}),
            html.Button("Connexion", id="admin-login-btn", className="btn-secondary"),
        ]
    if ADMIN_PASSWORD and password == ADMIN_PASSWORD:
        return True, [html.Span("✓ Admin", className="admin-badge", style={"marginRight": "6px"}),
                        html.Button("Déconnexion", id="admin-login-btn", className="btn-secondary")]
    return False, [
        dcc.Input(id="admin-password-input", type="password", placeholder="Mot de passe incorrect",
                    style={"width": "160px", "marginRight": "6px"}),
        html.Button("Connexion", id="admin-login-btn", className="btn-secondary"),
    ]


@app.callback(
    Output("active-tab-store", "data"),
    Input({"type": "nav-item", "index": ALL}, "n_clicks"),
    prevent_initial_call=True,
)
def switch_tab(n_clicks_list):
    triggered = ctx.triggered_id
    if triggered:
        return triggered["index"]
    return dash.no_update


@app.callback(
    Output({"type": "nav-item", "index": ALL}, "className"),
    Input("active-tab-store", "data"),
)
def highlight_active_tab(active_tab):
    return ["nav-item active" if tab_id == active_tab else "nav-item" for tab_id, _, _ in TABS]


@app.callback(
    Output("page-content", "children"),
    Input("active-tab-store", "data"),
    Input("theme-store", "data"),
    Input("is-admin-store", "data"),
)
def render_page(active_tab, theme, is_admin):
    results = get_results()
    renderer = TAB_RENDERERS.get(active_tab, TAB_RENDERERS["overview"])
    return renderer(results, theme, is_admin)


@app.callback(
    Output("indicator-detail-container", "children"),
    Input("indicator-select", "value"),
    Input("theme-store", "data"),
)
def update_indicator_detail(indicator_id, theme):
    if not indicator_id:
        return dash.no_update
    results = get_results()
    return render_indicator_detail(indicator_id, results, theme)


@app.callback(
    Output({"type": "diag-output", "index": MATCH}, "children"),
    Input({"type": "diag-btn", "index": MATCH}, "n_clicks"),
    prevent_initial_call=True,
)
def run_diagnosis(n_clicks):
    indicator_id = ctx.triggered_id["index"]
    results = get_results()
    result = next(r for r in results if r["id"] == indicator_id)
    ok, text = ai_engine.diagnose_indicator(result)
    style = {"color": "var(--text)"} if ok else {"color": "var(--warn)"}
    return html.Div(text, style=style)


@app.callback(
    Output("carnet-feedback", "children"),
    Output("carnet-table-container", "children"),
    Input("carnet-submit", "n_clicks"),
    State("carnet-indicator", "value"),
    State("carnet-decision", "value"),
    State("carnet-note", "value"),
    prevent_initial_call=True,
)
def submit_carnet(n_clicks, indicator_name, decision, note):
    if not indicator_name or not (decision or note):
        return "Renseigne au moins l'indicateur et une décision ou une note.", dash.no_update
    learning_log.add_entry(indicator_name, decision or "", note or "")
    entries = learning_log.load_entries()
    rows = [html.Tr([html.Td(e["date"]), html.Td(e["indicator"]), html.Td(e["decision"]), html.Td(e["note"])])
             for e in entries]
    table = html.Table([
        html.Thead(html.Tr([html.Th(h) for h in ["Date", "Indicateur", "Décision", "Leçon apprise"]])),
        html.Tbody(rows),
    ], className="data-table")
    return "Entrée enregistrée.", table


@app.callback(
    Output("carnet-ai-output", "children"),
    Input("carnet-ai-btn", "n_clicks"),
    prevent_initial_call=True,
)
def summarize_carnet(n_clicks):
    entries = learning_log.load_entries()
    ok, text = ai_engine.summarize_learning_log(entries)
    style = {"color": "var(--text)"} if ok else {"color": "var(--warn)"}
    return html.Div(text, style=style)


@app.callback(
    Output("report-download", "data"),
    Output("report-feedback", "children"),
    Input("report-generate-btn", "n_clicks"),
    State("report-ai-checkbox", "value"),
    prevent_initial_call=True,
)
def generate_report(n_clicks, ai_checked):
    results = get_results()
    ai_text = None
    feedback = ""
    if "ai" in (ai_checked or []):
        ok, text = ai_engine.generate_donor_narrative(results)
        if ok:
            ai_text = text
        else:
            feedback = f"Synthèse IA indisponible ({text}) — rapport généré sans elle."
    output_path = "/tmp/rapport_alerto.docx"
    build_donor_report(PROJECT_NAME, PROJECT_OWNER, results, ai_text, output_path)
    filename = f"rapport_alerto_{date.today().strftime('%Y%m%d')}.docx"
    return dcc.send_file(output_path, filename=filename), feedback


if __name__ == "__main__":
    app.run(debug=False, host="0.0.0.0", port=8050)
