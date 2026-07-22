import pytest
import pandas as pd
from pathlib import Path
from datetime import datetime, timezone, timedelta
import json
from ingestion.raw_data_validator import validate_ingested_data, IngestionValidationReport
from orchestrator.cli_controller import (
    bind_ui_payload_to_config,
    register_execution_hook,
    clear_execution_hooks,
    get_registered_hooks
)
from orchestrator.pipeline_executor import run_custom_analysis_flow

@pytest.fixture
def raw_test_df() -> pd.DataFrame:
    """Génère un DataFrame brut intégrant une inversion volontaire de prix et une bougie ouverte."""
    now = datetime.now(timezone.utc)
    start_time = now - timedelta(hours=3)
    start_time = start_time.replace(minute=0, second=0, microsecond=0)
    
    # 13 bougies régulières + 1 bougie ouverte dans le futur
    dates = pd.date_range(start=start_time, periods=14, freq="15min", tz="UTC")
    data = {
        "open": [100.0] * 14,
        "high": [105.0] * 14,
        "low": [95.0] * 14,
        "close": [100.0] * 14,
        "volume": [1000.0] * 14
    }
    # Forçage d'une inversion High < Low sur la première bougie indexée
    data["high"][0] = 90.0
    data["low"][0] = 110.0
    
    # Rallonger le dernier élément pour forcer le rejet de bougie ouverte (lookahead prevention)
    dates_list = list(dates)
    dates_list[-1] = now + timedelta(minutes=5)
    
    df = pd.DataFrame(data, index=dates_list)
    df.index.name = "timestamp"
    return df

def test_raw_data_validator_repairs_and_drops_open(raw_test_df: pd.DataFrame):
    cleaned_df, report = validate_ingested_data(raw_test_df)
    
    # 1. Vérification que la dernière bougie ouverte est écartée
    assert len(cleaned_df) == 13
    
    # 2. Vérification que l'inversion High < Low est réparée par permutation
    assert report.price_inversions == 1
    assert report.repaired_records == 1
    
    # Première bougie à l'index 0 doit avoir High = 110 et Low = 90
    assert cleaned_df["high"].iloc[0] == 110.0
    assert cleaned_df["low"].iloc[0] == 90.0

def test_cli_controller_payload_binding(tmp_path: Path):
    payload = {
        "workspace_root": str(tmp_path),
        "pipeline": {
            "symbol": "BTCUSDT",
            "base_timeframe": "15m",
            "upscale_timeframes": ["1h", "4h"],
            "start_date": "2026-01-01"
        },
        "base_analysis": {
            "analysis_horizon": 12,
            "timeframes_to_analyze": ["1h"]
        },
        "threshold_analysis": {
            "analysis_horizon": 24,
            "threshold_pct": 1.5,
            "timeframes_to_analyze": ["4h"]
        }
    }
    
    config = bind_ui_payload_to_config(payload)
    
    assert config.pipeline.symbol == "BTCUSDT"
    assert config.pipeline.base_timeframe == "15m"
    assert config.pipeline.upscale_timeframes == ["1h", "4h"]
    assert config.base_analysis.analysis_horizon == 12
    assert config.threshold_analysis.threshold_pct == 1.5

def test_cli_controller_invalid_payload_raises_error():
    invalid_payload = {
        "pipeline": {
            "symbol": "BTCUSDT",
            "base_timeframe": "1h",  # Invalide, attendu 15m
            "start_date": "2026-01-01"
        }
    }
    with pytest.raises(ValueError, match="Le timeframe de base"):
        bind_ui_payload_to_config(invalid_payload)

def test_pipeline_executor_runs_and_fires_hooks(tmp_path: Path):
    clear_execution_hooks()
    
    fired_events = []
    def hook_listener(payload):
        fired_events.append(payload.get("run_id"))
        
    register_execution_hook("on_pipeline_started", hook_listener)
    register_execution_hook("on_ingestion_complete", hook_listener)
    register_execution_hook("on_transformation_complete", hook_listener)
    register_execution_hook("on_pipeline_completed", hook_listener)
    
    # Payload d'intégration de test avec un horizon de date court pour la rapidité d'exécution réelle
    payload = {
        "workspace_root": str(tmp_path),
        "pipeline": {
            "symbol": "BTCUSDT",
            "base_timeframe": "15m",
            "upscale_timeframes": ["30m"],
            "start_date": "1 day ago UTC"  # Date très courte pour optimiser les requêtes Binance de VectorBT Pro
        }
    }
    
    config = bind_ui_payload_to_config(payload)
    run_dir = run_custom_analysis_flow(config)
    
    assert run_dir.exists()
    assert (run_dir / "run_manifest.json").exists()
    
    # Chargement du manifest final
    with open(run_dir / "run_manifest.json", "r") as f:
        manifest = json.load(f)
    assert manifest["status"] == "COMPLETED"
    
    # Vérification du déclenchement séquentiel ordonné de l'intégralité des hooks enregistrés
    assert len(fired_events) == 4
    for event_run_id in fired_events:
        assert event_run_id == config.run_id