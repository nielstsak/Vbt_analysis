import json
from pathlib import Path
from typing import Dict, Any, Optional
from datetime import datetime, timezone

from orchestrator.cli_controller import GlobalExecutionConfig, get_registered_hooks
from data_management.storage_gateway import create_local_run_directory, write_parquet_atomic
from data_management.partition_manager import resolve_run_partition_path
from ingestion.binance_client_connector import fetch_historical_ohlcv_to_now
from ingestion.raw_data_validator import validate_ingested_data
from transformation.timeframe_resampler import resample_ohlcv_to_target, verify_resampled_volume_sum
from transformation.symbol_isolation_enforcer import enforce_symbol_sandbox

def trigger_event(event_name: str, payload: Dict[str, Any]) -> None:
    """Exécute tous les hooks enregistrés pour l'événement désigné.

    Args:
        event_name (str): Nom de l'événement.
        payload (Dict[str, Any]): Données contextuelles associées.
    """
    hooks = get_registered_hooks(event_name)
    for callback in hooks:
        try:
            callback(payload)
        except Exception as callback_err:
            # Sécurisation du flux d'exécution principal contre d'éventuels crashs des callbacks
            print(f"[Warning] Échec d'exécution du hook '{event_name}' : {str(callback_err)}")

def run_custom_analysis_flow(config: GlobalExecutionConfig) -> Path:
    """Orchestre la séquence globale d'exécution du pipeline de traitement et d'analyse.

    Args:
        config (GlobalExecutionConfig): Configuration unifiée d'exécution du run.

    Returns:
        Path: Le chemin physique du dossier de run contenant les résultats.
    """
    # 1. Initialisation de l'environnement de run
    run_dir = create_local_run_directory(config.workspace_root, config.run_id)
    manifest_path = run_dir / "run_manifest.json"
    
    # Enregistrement initial du manifest
    manifest = {
        "run_id": config.run_id,
        "status": "RUNNING",
        "start_time": datetime.now(timezone.utc).isoformat(),
        "symbol": config.pipeline.symbol,
        "base_timeframe": config.pipeline.base_timeframe,
        "upscale_timeframes": config.pipeline.upscale_timeframes,
        "config": {
            "start_date": config.pipeline.start_date,
            "has_base_analysis": config.base_analysis is not None,
            "has_threshold_analysis": config.threshold_analysis is not None
        }
    }
    
    with open(manifest_path, "w", encoding="utf-8") as f:
        json.dump(manifest, f, indent=4)

    trigger_event("on_pipeline_started", {"run_id": config.run_id, "run_dir": run_dir})

    try:
        # Enforcing symbol sandbox context
        with enforce_symbol_sandbox(config.pipeline.symbol):
            
            # --- PHASE 1 : INGESTION & VALIDATION (BRONZE) ---
            trigger_event("on_ingestion_started", {"run_id": config.run_id})
            
            raw_data = fetch_historical_ohlcv_to_now(
                symbol=config.pipeline.symbol,
                base_timeframe=config.pipeline.base_timeframe,
                start_date=config.pipeline.start_date
            )
            
            cleaned_raw, report = validate_ingested_data(raw_data)
            
            bronze_partition = resolve_run_partition_path(
                run_dir=run_dir,
                symbol=config.pipeline.symbol,
                timeframe=config.pipeline.base_timeframe,
                phase="raw"
            )
            write_parquet_atomic(cleaned_raw, bronze_partition / "bronze_ohlcv.parquet")
            
            trigger_event("on_ingestion_complete", {
                "run_id": config.run_id,
                "report": report,
                "total_records": len(cleaned_raw)
            })

            # --- PHASE 2 : DEVALUATION ET RE-ECHANTILLONNAGE (SILVER) ---
            trigger_event("on_transformation_started", {"run_id": config.run_id})
            
            resampled_map = {}
            for target_tf in config.pipeline.upscale_timeframes:
                resampled_df = resample_ohlcv_to_target(cleaned_raw, target_tf)
                
                # Vérification de la conservation des volumes
                if not verify_resampled_volume_sum(cleaned_raw, resampled_df):
                    raise RuntimeError(f"Erreur de conservation de volume lors de l'upscaling vers {target_tf}")
                
                silver_partition = resolve_run_partition_path(
                    run_dir=run_dir,
                    symbol=config.pipeline.symbol,
                    timeframe=target_tf,
                    phase="resampled"
                )
                write_parquet_atomic(resampled_df, silver_partition / "silver_ohlcv.parquet")
                resampled_map[target_tf] = resampled_df
                
            trigger_event("on_transformation_complete", {
                "run_id": config.run_id,
                "upscaled_timeframes": list(resampled_map.keys())
            })

            # --- PLUGS DE TRANSITION POUR LES PHASES D'ANALYSES (FUTUR ET COUCHE GOLD) ---
            if config.base_analysis:
                trigger_event("on_base_analysis_started", {"run_id": config.run_id})
                # Calculs mathématiques détaillés (Phase 3) seront rattachés ici
                trigger_event("on_base_analysis_complete", {"run_id": config.run_id})

            if config.threshold_analysis:
                trigger_event("on_threshold_analysis_started", {"run_id": config.run_id})
                # Calculs mathématiques de barrières (Phase 3) seront rattachés ici
                trigger_event("on_threshold_analysis_complete", {"run_id": config.run_id})

        # Mise à jour du statut final du run à COMPLETED
        manifest["status"] = "COMPLETED"
        manifest["end_time"] = datetime.now(timezone.utc).isoformat()
        
        with open(manifest_path, "w", encoding="utf-8") as f:
            json.dump(manifest, f, indent=4)
            
        trigger_event("on_pipeline_completed", {"run_id": config.run_id, "run_dir": run_dir})
        return run_dir

    except Exception as exc:
        # Enregistrement de l'état de crash dans le manifest local du run
        manifest["status"] = "FAILED"
        manifest["end_time"] = datetime.now(timezone.utc).isoformat()
        manifest["error_reason"] = str(exc)
        
        with open(manifest_path, "w", encoding="utf-8") as f:
            json.dump(manifest, f, indent=4)
            
        trigger_event("on_pipeline_failed", {"run_id": config.run_id, "error": str(exc)})
        raise RuntimeError(f"Le pipeline de traitement a échoué : {str(exc)}") from exc