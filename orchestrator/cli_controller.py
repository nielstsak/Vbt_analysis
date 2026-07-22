import uuid
import re
from pathlib import Path
from dataclasses import dataclass, field
from typing import List, Dict, Any, Callable, Optional
from datetime import datetime, timezone

@dataclass(frozen=True)
class DataPipelineParams:
    symbol: str
    base_timeframe: str
    upscale_timeframes: List[str]
    start_date: str

@dataclass(frozen=True)
class BaseAnalysisParams:
    symbol: str
    timeframes_to_analyze: List[str]
    analysis_horizon: int

@dataclass(frozen=True)
class ThresholdAnalysisParams:
    symbol: str
    timeframes_to_analyze: List[str]
    analysis_horizon: int
    threshold_pct: float

@dataclass(frozen=True)
class GlobalExecutionConfig:
    run_id: str
    workspace_root: Path
    pipeline: DataPipelineParams
    base_analysis: Optional[BaseAnalysisParams] = None
    threshold_analysis: Optional[ThresholdAnalysisParams] = None

# Registre d'événements global thread-safe pour les hooks du pipeline
_HOOK_REGISTRY: Dict[str, List[Callable[[Dict[str, Any]], None]]] = {}

def register_execution_hook(event_name: str, callback: Callable[[Dict[str, Any]], None]) -> None:
    """Enregistre un callback réactif associé à un événement du pipeline.

    Args:
        event_name (str): Nom de l'événement cible (ex: 'on_ingestion_complete').
        callback (Callable): Fonction exécutée lors du déclenchement.
    """
    cleaned_event = event_name.strip().lower()
    if cleaned_event not in _HOOK_REGISTRY:
        _HOOK_REGISTRY[cleaned_event] = []
    _HOOK_REGISTRY[cleaned_event].append(callback)

def clear_execution_hooks() -> None:
    """Vide l'intégralité du registre des hooks enregistrés (utile pour les tests)."""
    _HOOK_REGISTRY.clear()

def get_registered_hooks(event_name: str) -> List[Callable[[Dict[str, Any]], None]]:
    """Retourne la liste des fonctions de callback associées à un événement.

    Args:
        event_name (str): Nom de l'événement.

    Returns:
        List[Callable]: Liste des fonctions de rappel enregistrées.
    """
    return _HOOK_REGISTRY.get(event_name.strip().lower(), [])

def bind_ui_payload_to_config(payload: Dict[str, Any]) -> GlobalExecutionConfig:
    """Traduit et valide les configurations dynamiques issues de l'UI en configuration globale typée.

    Args:
        payload (Dict[str, Any]): Dictionnaire brut provenant du contrôleur UI.

    Returns:
        GlobalExecutionConfig: Structure de configuration immuable et validée.
    """
    # 1. Extraction et validation des chemins
    workspace_path_str = payload.get("workspace_root", "./workspace")
    workspace_root = Path(workspace_path_str).resolve()

    # 2. Pipeline de Données de Base
    pipeline_raw = payload.get("pipeline")
    if not pipeline_raw:
        raise ValueError("Les paramètres de 'pipeline' sont obligatoires.")
        
    symbol = str(pipeline_raw.get("symbol", "")).strip().upper()
    if not symbol:
        raise ValueError("Le paramètre 'symbol' du pipeline est obligatoire.")
        
    base_tf = str(pipeline_raw.get("base_timeframe", "15m")).strip().lower()
    if base_tf != "15m":
        raise ValueError("Le timeframe de base ('base_timeframe') doit être fixé strictement à '15m'.")

    upscale_tfs = [str(tf).strip().lower() for tf in pipeline_raw.get("upscale_timeframes", [])]
    for tf in upscale_tfs:
        if not re.match(r"^(?:\d+h)?(?:\d+m)?$", tf):
            raise ValueError(f"Format de timeframe invalide dans la liste d'upscale : {tf}")

    start_date = str(pipeline_raw.get("start_date", "")).strip()
    if not start_date:
        raise ValueError("La date de début ('start_date') est obligatoire.")

    pipeline_params = DataPipelineParams(
        symbol=symbol,
        base_timeframe=base_tf,
        upscale_timeframes=upscale_tfs,
        start_date=start_date
    )

    # 3. Analyse de Base (Écarts & Extrema d'horizons futurs)
    base_analysis_params = None
    base_raw = payload.get("base_analysis")
    if base_raw:
        analysis_horizon = int(base_raw.get("analysis_horizon", 0))
        if analysis_horizon <= 0:
            raise ValueError("L'horizon d'analyse de base ('analysis_horizon') doit être strictement positif.")
            
        tfs_to_analyze = [str(tf).strip().lower() for tf in base_raw.get("timeframes_to_analyze", [])]
        base_analysis_params = BaseAnalysisParams(
            symbol=symbol,
            timeframes_to_analyze=tfs_to_analyze,
            analysis_horizon=analysis_horizon
        )

    # 4. Analyse des Seuils (Barrières conditionnelles)
    threshold_analysis_params = None
    thresh_raw = payload.get("threshold_analysis")
    if thresh_raw:
        analysis_horizon = int(thresh_raw.get("analysis_horizon", 0))
        if analysis_horizon <= 0:
            raise ValueError("L'horizon d'analyse des seuils ('analysis_horizon') doit être strictement positif.")
            
        threshold_pct = float(thresh_raw.get("threshold_pct", 0.0))
        if threshold_pct <= 0.0:
            raise ValueError("La valeur du seuil de variation ('threshold_pct') doit être supérieure à 0.0.")
            
        tfs_to_analyze = [str(tf).strip().lower() for tf in thresh_raw.get("timeframes_to_analyze", [])]
        threshold_analysis_params = ThresholdAnalysisParams(
            symbol=symbol,
            timeframes_to_analyze=tfs_to_analyze,
            analysis_horizon=analysis_horizon,
            threshold_pct=threshold_pct
        )

    # Génération d'un Run ID unique intégrant l'horodatage
    timestamp_str = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
    short_uuid = str(uuid.uuid4())[:8]
    run_id = f"run_{timestamp_str}_{short_uuid}"

    return GlobalExecutionConfig(
        run_id=run_id,
        workspace_root=workspace_root,
        pipeline=pipeline_params,
        base_analysis=base_analysis_params,
        threshold_analysis=threshold_analysis_params
    )