import dash_bootstrap_components as dbc
from dash import html
from presentation.ui.interfaces import AbstractPageView

class ThresholdAnalysisTab(AbstractPageView):
    """Générateur de la vue d'Évaluation des franchissements de seuils (barrières booléennes et synthèses)."""

    def __init__(self, tab_id: str = "page-threshold"):
        self._tab_id: str = tab_id

    def build_layout(self) -> html.Div:
        layout = html.Div([
            html.P(
                "Phase 3 : Évaluation booléenne du franchissement de seuils de variation par rapport au prix de Clôture.",
                className="text-muted mt-3"
            ),
            html.Label("Symbole Associé (Déjà Ingesté) :", className="fw-bold mt-2"),
            dbc.Input(
                id="thresh-symbol",
                type="text",
                value="BTCUSDT",
                placeholder="Ex: BTCUSDT...",
                className="mb-3"
            ),
            html.Label("Timeframes à Analyser (séparés par virgules) :", className="fw-bold"),
            dbc.Input(
                id="thresh-tfs",
                type="text",
                value="1h, 4h",
                placeholder="Ex: 1h, 4h...",
                className="mb-3"
            ),
            html.Label("Horizon de Scan (nombre de bougies) :", className="fw-bold"),
            dbc.Input(
                id="thresh-horizon",
                type="number",
                value=12,
                step=1,
                min=1,
                className="mb-3"
            ),
            html.Label("Seuil de variation de prix (%) :", className="fw-bold"),
            dbc.Input(
                id="thresh-pct",
                type="number",
                value=1.5,
                step=0.1,
                min=0.1,
                className="mb-4"
            ),
            dbc.Button(
                "Lancer l'Analyse des Seuils",
                id="btn-thresh-run",
                color="danger",
                className="w-100 py-2 fw-bold"
            )
        ], className="p-3")
        return layout