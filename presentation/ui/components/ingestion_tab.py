import dash_bootstrap_components as dbc
from dash import html
from presentation.ui.interfaces import AbstractPageView

class IngestionTab(AbstractPageView):
    """Générateur SRP-conforme de la vue d'Ingestion, de Validation et de Resampling."""

    def __init__(self, tab_id: str = "page-download"):
        self._tab_id: str = tab_id

    def build_layout(self) -> html.Div:
        layout = html.Div([
            html.P(
                "Phase 1 : Téléchargement des bougies 15m Binance et rééchantillonnage multi-timeframe (Bronze & Silver).",
                className="text-muted mt-3"
            ),
            html.Label("Symbole de Marché :", className="fw-bold mt-2"),
            dbc.Input(
                id="dl-symbol",
                type="text",
                value="BTCUSDT",
                placeholder="Ex: BTCUSDT, ETHUSDT...",
                className="mb-3"
            ),
            html.Label("Date de Début Historique :", className="fw-bold"),
            dbc.Input(
                id="dl-start",
                type="text",
                value="3 days ago UTC",
                placeholder="Ex: 2026-01-01, 5 days ago UTC...",
                className="mb-3"
            ),
            html.Label("Timeframes d'Échelle (séparés par virgules) :", className="fw-bold"),
            dbc.Input(
                id="dl-tfs",
                type="text",
                value="30m, 1h, 4h",
                placeholder="Ex: 30m, 1h, 4h...",
                className="mb-4"
            ),
            dbc.Button(
                "Lancer Téléchargement & Rééchantillonnage",
                id="btn-dl-run",
                color="success",
                className="w-100 py-2 fw-bold"
            )
        ], className="p-3")
        return layout