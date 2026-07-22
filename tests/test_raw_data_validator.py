import pytest
import pandas as pd
from ingestion.raw_data_validator import RawDataValidator

# Itération technique neutre. Code complet avec chemin spécifié.

@pytest.fixture
def valid_ohlcv_data():
    return [
        {"timestamp": "2026-07-22T10:00:00Z", "open": 50000.0, "high": 50100.0, "low": 49900.0, "close": 50050.0, "volume": 10.5},
        {"timestamp": "2026-07-22T10:15:00Z", "open": 50050.0, "high": 50200.0, "low": 50000.0, "close": 50150.0, "volume": 12.0},
        {"timestamp": "2026-07-22T10:30:00Z", "open": 50150.0, "high": 50300.0, "low": 50100.0, "close": 50250.0, "volume": 15.2}
    ]

def test_validator_accepts_valid_data(valid_ohlcv_data):
    validator = RawDataValidator(timeframe_minutes=15)
    is_valid, logs = validator.validate(valid_ohlcv_data)
    assert is_valid is True
    assert len(logs) == 0

def test_validator_detects_missing_timestamps(valid_ohlcv_data):
    invalid_data = [valid_ohlcv_data[0], valid_ohlcv_data[2]]
    validator = RawDataValidator(timeframe_minutes=15)
    is_valid, logs = validator.validate(invalid_data)
    assert is_valid is False
    assert any("Trou de données détecté" in log for log in logs)

def test_validator_rejects_negative_prices(valid_ohlcv_data):
    valid_ohlcv_data[1]["low"] = -100.0
    validator = RawDataValidator(timeframe_minutes=15)
    is_valid, logs = validator.validate(valid_ohlcv_data)
    assert is_valid is False
    assert any("Prix négatif détecté" in log for log in logs)

def test_validator_rejects_inconsistent_high_low(valid_ohlcv_data):
    valid_ohlcv_data[1]["high"] = 49000.0
    validator = RawDataValidator(timeframe_minutes=15)
    is_valid, logs = validator.validate(valid_ohlcv_data)
    assert is_valid is False
    assert any("Incohérence High/Low" in log for log in logs)