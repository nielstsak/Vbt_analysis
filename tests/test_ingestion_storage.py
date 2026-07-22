import pytest
import pandas as pd
import numpy as np
from datetime import datetime, timezone, timedelta
from pathlib import Path

from ingestion.raw_data_validator import RawDataValidator
from data_management.storage_gateway import BronzeStorageGateway

@pytest.fixture
def valid_ohlcv_data() -> pd.DataFrame:
    base_time = datetime(2023, 1, 1, 0, 0, tzinfo=timezone.utc)
    times = [base_time + timedelta(minutes=15 * i) for i in range(5)]
    df = pd.DataFrame({
        'Open': [100.0, 101.0, 102.0, 101.5, 103.0],
        'High': [102.0, 103.0, 103.5, 102.0, 105.0],
        'Low': [99.0, 100.0, 101.0, 100.0, 102.0],
        'Close': [101.0, 102.0, 101.5, 103.0, 104.0],
        'Volume': [1000, 1100, 1200, 900, 1500]
    }, index=pd.DatetimeIndex(times, name='timestamp'))
    return df

def test_validator_accepts_valid_data(valid_ohlcv_data: pd.DataFrame):
    validator = RawDataValidator()
    is_valid, logs = validator.validate(valid_ohlcv_data)
    assert is_valid is True
    assert len(logs) == 0

def test_validator_rejects_missing_columns(valid_ohlcv_data: pd.DataFrame):
    invalid_df = valid_ohlcv_data.drop(columns=['Volume'])
    validator = RawDataValidator()
    is_valid, logs = validator.validate(invalid_df)
    assert is_valid is False
    assert any("Missing mandatory columns" in log for log in logs)

def test_validator_detects_time_gaps(valid_ohlcv_data: pd.DataFrame):
    # Suppression de l'index 2 pour créer un trou de 30m au lieu de 15m
    gapped_df = valid_ohlcv_data.drop(valid_ohlcv_data.index[2])
    validator = RawDataValidator()
    is_valid, logs = validator.validate(gapped_df)
    assert is_valid is True  # La donnée reste techniquement valide pour le stockage
    assert any("Time gap detected" in log for log in logs)

def test_storage_gateway_isolation(tmp_path: Path, valid_ohlcv_data: pd.DataFrame):
    gateway = BronzeStorageGateway(base_path=tmp_path)
    symbol = "BTCUSDT"
    
    saved_path = gateway.save_raw_data(symbol, valid_ohlcv_data)
    
    assert saved_path.exists()
    assert saved_path.parent.name == symbol
    assert saved_path.suffix == '.parquet'
    
    # Vérification de l'intégrité de la lecture
    loaded_df = pd.read_parquet(saved_path)
    pd.testing.assert_frame_equal(valid_ohlcv_data, loaded_df)