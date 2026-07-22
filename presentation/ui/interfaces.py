import abc
from typing import Dict, Any, List, Tuple
from pathlib import Path
from dash import html

class AbstractPipelineService(abc.ABC):
    """Interface de service définissant la frontière de dépendance entre l'interface utilisateur et le moteur analytique.

    Respecte le Principe d'Inversion des Dépendances (DIP).
    """

    @abc.abstractmethod
    def run_ingestion_and_resampling(self, symbol: str, start_date: str, upscale_timeframes: List[str]) -> Tuple[str, Dict[str, Any]]:
        """Déclenche la phase d'ingestion Bronze et de rééchantillonnage Silver pour un symbole donné.

        Purpose & Logic:
            Transmet de manière sécurisée les paramètres d'entrée bruts à l'orchestrateur de données.
            Garantit l'absence d'effets de bord de calcul à l'intérieur de la vue UI.

        Args:
            symbol (str): Ticker de l'actif (ex: 'BTCUSDT').
            start_date (str): Expression de date de début (ex: '3 days ago UTC').
            upscale_timeframes (List[str]): Timeframes d'échelles visés.

        Returns:
            Tuple[str, Dict[str, Any]]: Message de statut d'exécution et rapport d'audit d'ingestion.
        """
        pass

    @abc.abstractmethod
    def run_base_analysis(self, symbol: str, timeframes_to_analyze: List[str], analysis_horizon: int) -> Tuple[str, Path]:
        """Déclenche les calculs d'écarts intraday et d'extrema d'horizons futurs (Analyse Base).

        Purpose & Logic:
            Vérifie la présence préalable de données Silver rééchantillonnées, puis exécute
            vectoriellement l'extraction des écarts par rapport à l'ouverture.

        Args:
            symbol (str): Ticker de l'actif.
            timeframes_to_analyze (List[str]): Horizons temporels ciblés.
            analysis_horizon (int): Nombre maximal de bougies futures à évaluer.

        Returns:
            Tuple[str, Path]: Message de succès et chemin physique du répertoire de run mis à jour.
        """
        pass

    @abc.abstractmethod
    def run_threshold_analysis(self, symbol: str, timeframes_to_analyze: List[str], analysis_horizon: int, threshold_pct: float) -> Tuple[str, Path]:
        """Déclenche l'évaluation des franchissements de seuils en pourcentage (Analyse Seuils).

        Purpose & Logic:
            Filtre les extrema, calcule les passages de barrières haussiers/baissiers par rapport aux Clôtures,
            puis compile, fusionne et génère les exports visuels (heatmaps PNG) et rapports (Markdown).

        Args:
            symbol (str): Ticker de l'actif.
            timeframes_to_analyze (List[str]): Horizons temporels ciblés.
            analysis_horizon (int): Horizon prospectif de scan.
            threshold_pct (float): Pourcentage d'écart cible (ex: 1.5).

        Returns:
            Tuple[str, Path]: Message de succès et chemin du répertoire de run finalisé.
        """
        pass

    @abc.abstractmethod
    def get_run_history_options(self) -> List[Dict[str, str]]:
        """Scanne le répertoire d'espace de travail pour lister les runs valides disponibles.

        Returns:
            List[Dict[str, str]]: Liste d'options de dropdown associant labels et chemins absolus de runs.
        """
        pass


class AbstractPageView(abc.ABC):
    """Interface définissant une page ou un panneau de contrôle modulaire de l'interface utilisateur.

    Respecte le Principe de Responsabilité Unique (SRP) pour l'affichage de chaque vue.
    """

    @abc.abstractmethod
    def build_layout(self) -> html.Div:
        """Construit et retourne le conteneur HTML/Dash d'éléments DOM de la page.

        Purpose & Logic:
            Assemble l'arborescence graphique de l'onglet sans intégrer de logique de callback ou de requêtes I/O.

        Returns:
            html.Div: Conteneur de mise en page réactif.
        """
        pass