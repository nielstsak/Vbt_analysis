import pytest
import pandas as pd
from datetime import datetime, timezone, timedelta
from transformation.symbol_isolation_enforcer import SymbolIsolationEnforcer
from transformation.timeframe_resampler import TimeframeResampler

@pytest.fixture
def sample_15m_data() -> pd.DataFrame:
    times = [datetime(2023, 1, 1, 0, 0, tzinfo=timezone.utc) + timedelta(minutes=15 * i) for i in range(4)]
    return pd.DataFrame({
        'Open': [100.0, 101.0, 102.0, 101.5],
        'High': [102.0, 103.0, 103.5, 102.0],
        'Low': [99.0, 100.0, 101.0, 100.0],
        'Close': [101.0, 102.0, 101.5, 101.0],
        'Volume': [1000, 1100, 1200, 900]
    }, index=pd.DatetimeIndex(times, name='timestamp'))

def test_symbol_isolation_lock_and_purge():
    purged = False
    
    def mock_purge():
        nonlocal purged
        purged = True

    enforcer = SymbolIsolationEnforcer(purge_callback=mock_purge)
    enforcer.lock_symbol("BTCUSDT")
    
    assert enforcer.get_current_symbol() == "BTCUSDT"
    
    enforcer.lock_symbol("ETHUSDT")
    assert enforcer.get_current_symbol() == "ETHUSDT"
    assert purged is True

def test_symbol_isolation_rejection():
    enforcer = SymbolIsolationEnforcer()
    with pytest.raises(ValueError):
        enforcer.validate_context("BTCUSDT")

def test_timeframe_resampling(sample_15m_data: pd.DataFrame):
    enforcer = SymbolIsolationEnforcer()
    enforcer.lock_symbol("BTCUSDT")
    resampler = TimeframeResampler(enforcer)
    
    resampled_1h = resampler.resample(sample_15m_data, "1h", "BTCUSDT")
    
    assert len(resampled_1h) == 1
    assert resampled_1h.iloc[0]['Open'] == 100.0
    assert resampled_1h.iloc[0]['High'] == 103.5
    assert resampled_1h.iloc[0]['Low'] == 99.0
    assert resampled_1h.iloc[0]['Close'] == 101.0
    assert resampled_1h.iloc[0]['Volume'] == 4200
    assert resampled_1h.index[0] == datetime(2023, 1, 1, 0, 0, tzinfo=timezone.utc)