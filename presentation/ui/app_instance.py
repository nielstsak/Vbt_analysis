from typing import Optional
import dash
import dash_bootstrap_components as dbc
def get_app_instance() -> dash.Dash:
    """Initialise ou retourne l'instance unique globale (Singleton) de l'application Dash.

    Purpose & Logic:
        Garantit qu'une seule instance de Dash n'est configurée à travers tout le cycle
        d'exécution de l'interface, résolvant ainsi nativement les conflits d'importations circulaires
        entre les composants d'interface, la structure de la mise en page (layout) et les contrôleurs (callbacks).

    Args:
        None

    Returns:
        dash.Dash: L'instance configurée de l'application Dash.

    Guardrails & Boundary Checks:
        - Si l'instance `app` est déjà initialisée, elle est renvoyée immédiatement sans reconfiguration.
        - Enforce l'application stricte du thème CSS `dbc.themes.DARKLY`.

    Failure Modes & Mitigations:
        - Initialisation prématurée : Lève une RuntimeError si l'importation de callbacks est tentée 
          avant l'exécution de cette fabrique (factory).
    """
    ...