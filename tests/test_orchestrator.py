import pytest
import pandas as pd
from datetime import datetime, timezone, timedelta
from pathlib import Path

from ingestion.raw_data_validator import RawDataValidator
from data_management.storage_gateway import BronzeStorageGateway
from orchestrator.pipeline_executor import IngestionPipeline

@pytest.fixture
def valid_ohlcv_data() -> pd.DataFrame:
    base_time = datetime(2023, 1, 1, 0, 0, tzinfo=timezone.utc)
    times = [base_time + timedelta(minutes=15 * i) for i in range(5)]
    return pd.DataFrame({
        'Open': [100.0, 101.0, 102.0, 101.5, 103.0],
        'High': [102.0, 103.0, 103.5, 102.0, 105.0],
        'Low': [99.0, 100.0, 101.0, 100.0, 102.0],
        'Close': [101.0, 102.0, 101.5, 103.0, 104.0],
        'Volume': [1000, 1100, 1200, 900, 1500]
    }, index=pd.DatetimeIndex(times, name='timestamp'))

@pytest.fixture
def pipeline(tmp_path: Path) -> IngestionPipeline:
    validator = RawDataValidator()
    storage = BronzeStorageGateway(base_path=tmp_path)
    return IngestionPipeline(validator, storage)

def test_pipeline_execution_success(pipeline: IngestionPipeline, valid_ohlcv_data: pd.DataFrame):
    logs = []
    def mock_logger(msg: str):
        logs.append(msg)

    result = pipeline.execute("BTCUSDT", valid_ohlcv_data, mock_logger)

    assert result is not None
    assert "BTCUSDT" in result
    assert ".parquet" in result
    assert any("INFO" in log for log in logs)
    assert not pipeline.is_running()

def test_pipeline_prevents_concurrent_execution(pipeline: IngestionPipeline, valid_ohlcv_data: pd.DataFrame):
    logs = []
    
    pipeline._is_running = True
    
    result = pipeline.execute("BTCUSDT", valid_ohlcv_data, lambda msg: logs.append(msg))
    
    assert result is None
    assert any("already running" in log.lower() for log in logs)

def test_pipeline_halts_on_validation_failure(pipeline: IngestionPipeline, valid_ohlcv_data: pd.DataFrame):
    logs = []
    invalid_data = valid_ohlcv_data.drop(columns=['Volume'])
    
    result = pipeline.execute("ETHUSDT", invalid_data, lambda msg: logs.append(msg))
    
    assert result is None
    assert any("missing mandatory columns" in log.lower() for log in logs)
    assert not pipeline.is_running()