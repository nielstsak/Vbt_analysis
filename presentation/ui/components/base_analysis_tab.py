import dash_bootstrap_components as dbc
from dash import html
from presentation.ui.interfaces import AbstractPageView

class BaseAnalysisTab(AbstractPageView):
    """Générateur SRP-conforme de la vue d'Analyse Descriptive de Base (déviations et horizons glissants)."""

    def __init__(self, tab_id: str = "page-base"):
        self._tab_id: str = tab_id

    def build_layout(self) -> html.Div:
        layout = html.Div([
            html.P(
                "Phase 2 : Calcul vectorisé des déviations intraday et extrema d'horizons glissants par rapport à l'Ouverture.",
                className="text-muted mt-3"
            ),
            html.Label("Symbole Associé (Déjà Ingesté) :", className="fw-bold mt-2"),
            dbc.Input(
                id="base-symbol",
                type="text",
                value="BTCUSDT",
                placeholder="Ex: BTCUSDT...",
                className="mb-3"
            ),
            html.Label("Timeframes à Analyser (séparés par virgules) :", className="fw-bold"),
            dbc.Input(
                id="base-tfs",
                type="text",
                value="1h, 4h",
                placeholder="Ex: 1h, 4h...",
                className="mb-3"
            ),
            html.Label("Horizon d'Analyse (nombre de bougies) :", className="fw-bold"),
            dbc.Input(
                id="base-horizon",
                type="number",
                value=12,
                step=1,
                min=1,
                className="mb-4"
            ),
            dbc.Button(
                "Lancer l'Analyse de Base",
                id="btn-base-run",
                color="warning",
                className="w-100 py-2 fw-bold text-dark"
            )
        ], className="p-3")
        return layout