import os
import base64
import json
from pathlib import Path
import pandas as pd
import dash
from dash import dcc, html, Input, Output, State, dash_table
import dash_bootstrap_components as dbc

# Importations des composants et services d'architecture SOLID
from presentation.ui.services.run_manager_service import RunManagerService
from presentation.ui.components.ingestion_tab import IngestionTab
from presentation.ui.components.base_analysis_tab import BaseAnalysisTab
from presentation.ui.components.threshold_analysis_tab import ThresholdAnalysisTab

# Initialisation de l'application Dash
app = dash.Dash(
    __name__,
    external_stylesheets=[dbc.themes.DARKLY],
    title="CAE - SOLID Production Web Dashboard"
)

# Définition de l'espace de travail local
WORKSPACE_DIR = Path("./workspace")
WORKSPACE_DIR.mkdir(exist_ok=True)

# Instanciation du service injecté de gestion des runs (DIP)
run_service = RunManagerService(workspace_root=WORKSPACE_DIR)

# Instanciation des composants visuels découpés (SRP)
ingestion_view = IngestionTab(tab_id="page-download")
base_analysis_view = BaseAnalysisTab(tab_id="page-base")
threshold_analysis_view = ThresholdAnalysisTab(tab_id="page-threshold")

# Assemblage du Layout global réactif
app.layout = dbc.Container([
    dbc.Row([
        dbc.Col(html.H1("Crypto Analytics Engine - SOLID Dashboard", className="text-center my-4 text-primary"), width=12)
    ]),
    
    dbc.Row([
        # --- PANNEAU DE CONTRÔLE GAUCHE (ONGLETS MULTI-PAGES SOLID) ---
        dbc.Col([
            dbc.Card([
                dbc.CardHeader("Sélection de la Phase à Lancer", className="bg-primary text-white"),
                dbc.CardBody([
                    dbc.Tabs([
                        dbc.Tab(label="Téléchargement", tab_id="page-download", children=[ingestion_view.build_layout()]),
                        dbc.Tab(label="Analyse Base", tab_id="page-base", children=[base_analysis_view.build_layout()]),
                        dbc.Tab(label="Analyse Seuils", tab_id="page-threshold", children=[threshold_analysis_view.build_layout()]),
                    ], id="control-tabs", active_tab="page-download")
                ])
            ], className="mb-4"),
            
            # --- PANNEAU DE SÉLECTION D'HISTORIQUE ---
            dbc.Card([
                dbc.CardHeader("Historique des Runs Générés", className="bg-secondary text-white"),
                dbc.CardBody([
                    html.Label("Sélectionner un dossier de run :"),
                    dcc.Dropdown(id="run-selector", placeholder="Scanner ou choisir un run...", className="text-dark mb-3"),
                    dbc.Button("Rafraîchir l'historique", id="btn-scan", color="info", className="w-100"),
                ])
            ])
        ], md=5),
        
        # --- PANNEAU DE VISUALISATION DROIT (AFFICHAGE DES RÉSULTATS) ---
        dbc.Col([
            dbc.Tabs([
                dbc.Tab(label="Rapport de Synthèse", tab_id="tab-report", children=[
                    dbc.Card([
                        dbc.CardBody(id="report-output-panel", className="bg-light text-dark p-4", style={"whiteSpace": "pre-wrap", "fontFamily": "monospace", "maxHeight": "500px", "overflowY": "scroll"})
                    ], className="mt-3")
                ]),
                dbc.Tab(label="Graphiques", tab_id="tab-charts", children=[
                    dbc.Card([
                        dbc.CardBody(id="charts-output-panel", className="text-center")
                    ], className="mt-3")
                ]),
                dbc.Tab(label="Données Gold", tab_id="tab-table", children=[
                    dbc.Card([
                        dbc.CardBody(id="table-output-panel", className="p-3")
                    ], className="mt-3")
                ]),
            ], id="results-tabs", active_tab="tab-report"),
            
            # Console de journalisation d'événements
            html.Div(id="execution-log-console", className="mt-4 p-3 bg-black text-success rounded", style={"fontFamily": "monospace", "fontSize": "12px", "minHeight": "120px"})
        ], md=7)
    ])
], fluid=True)


# --- CALLBACK DE SÉQUENCE DES BOUTONS DE CONTRÔLE ---
@app.callback(
    [Output("execution-log-console", "children"),
     Output("run-selector", "options")],
    [Input("btn-dl-run", "n_clicks"),
     Input("btn-base-run", "n_clicks"),
     Input("btn-thresh-run", "n_clicks"),
     Input("btn-scan", "n_clicks")],
    [State("dl-symbol", "value"),
     State("dl-start", "value"),
     State("dl-tfs", "value"),
     State("base-symbol", "value"),
     State("base-tfs", "value"),
     State("base-horizon", "value"),
     State("thresh-symbol", "value"),
     State("thresh-tfs", "value"),
     State("thresh-horizon", "value"),
     State("thresh-pct", "value")],
    prevent_initial_call=True
)
def handle_control_callbacks(dl_click, base_click, thresh_click, scan_click,
                             dl_symbol, dl_start, dl_tfs_str,
                             base_symbol, base_tfs_str, base_horizon,
                             thresh_symbol, thresh_tfs_str, thresh_horizon, thresh_pct):
    ctx = dash.callback_context
    if not ctx.triggered:
        return "Tableau de bord initialisé.", []
        
    trigger_id = ctx.triggered[0]["prop_id"].split(".")[0]
    logs = []
    
    # 1. Étape d'ingestion et resampling
    if trigger_id == "btn-dl-run" and dl_click:
        tfs = [tf.strip().lower() for tf in dl_tfs_str.split(",") if tf.strip()]
        status, report = run_service.run_ingestion_and_resampling(dl_symbol, dl_start, tfs)
        logs = [status]
        
    # 2. Étape d'analyse des écarts de base
    elif trigger_id == "btn-base-run" and base_click:
        tfs = [tf.strip().lower() for tf in base_tfs_str.split(",") if tf.strip()]
        status, _ = run_service.run_base_analysis(base_symbol, tfs, int(base_horizon))
        logs = [status]
        
    # 3. Étape d'analyse des franchissements de barrières
    elif trigger_id == "btn-thresh-run" and thresh_click:
        tfs = [tf.strip().lower() for tf in thresh_tfs_str.split(",") if tf.strip()]
        status, _ = run_service.run_threshold_analysis(thresh_symbol, tfs, int(thresh_horizon), float(thresh_pct))
        logs = [status]

    # Re-scannage systématique des dossiers de run existants
    dropdown_options = run_service.get_run_history_options()
    return "\n".join(logs), dropdown_options


# --- CALLBACK DE CHARGEMENT DE RUN ---
@app.callback(
    [Output("report-output-panel", "children"),
     Output("charts-output-panel", "children"),
     Output("table-output-panel", "children")],
    [Input("run-selector", "value")]
)
def handle_run_selection(selected_run_path):
    if not selected_run_path:
        return "Sélectionnez un run existant dans l'historique de gauche pour charger les analyses.", "", ""
        
    run_dir = Path(selected_run_path)
    report_file = run_dir / "charts" / "summary_report.md"
    gold_parquet = run_dir / "data" / "gold_combined_metrics.parquet"
    charts_dir = run_dir / "charts"
    
    # 1. Lecture rapport Markdown
    report_text = "Rapport textuel indisponible pour ce run. Exécutez la phase d'analyse des seuils."
    if report_file.exists():
        report_text = report_file.read_text(encoding="utf-8")
        
    # 2. Encodage et chargement des heatmaps images PNG
    charts_images = []
    if charts_dir.exists():
        for img_path in charts_dir.glob("*.png"):
            encoded_image = base64.b64encode(img_path.read_bytes()).decode("ascii")
            charts_images.append(html.Div([
                html.H5(f"Visualisation : {img_path.name}", className="text-light mt-3"),
                html.Img(src=f"data:image/png;base64,{encoded_image}", style={"maxWidth": "100%", "height": "auto", "marginBottom": "20px"})
            ]))
    if not charts_images:
        charts_images = [html.P("Aucun graphique de seuils disponible pour ce run.")]

    # 3. Lecture et conversion tabulaire Parquet de la table Gold
    table_element = html.P("Aucune donnée matricielle Gold disponible.")
    if gold_parquet.exists():
        df = pd.read_parquet(gold_parquet).reset_index()
        table_element = dash_table.DataTable(
            data=df.to_dict("records"),
            columns=[{"name": i, "id": i} for i in df.columns],
            page_size=10,
            style_table={"overflowX": "auto"},
            style_header={"backgroundColor": "#222", "color": "#00bc8c", "fontWeight": "bold"},
            style_cell={"backgroundColor": "#333", "color": "#fff", "textAlign": "left", "fontSize": "13px"}
        )
        
    return report_text, charts_images, table_element


if __name__ == "__main__":
    app.run(debug=True, port=8050)