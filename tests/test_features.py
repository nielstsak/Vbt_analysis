import pytest
import pandas as pd
import numpy as np
from datetime import datetime, timezone, timedelta
from feature_engineering.intraday_deviation_calculator import IntradayDeviationCalculator

@pytest.fixture
def continuous_df() -> pd.DataFrame:
    times = [datetime(2023, 1, 1, 0, 0, tzinfo=timezone.utc) + timedelta(hours=1) * i for i in range(505)]
    df = pd.DataFrame(index=pd.DatetimeIndex(times, name='timestamp'))
    df['Open'] = 100.0
    df['High'] = 105.0
    df['Low'] = 95.0
    df['Close'] = 102.0
    return df

@pytest.fixture
def broken_df() -> pd.DataFrame:
    times = [
        datetime(2023, 1, 1, 0, 0, tzinfo=timezone.utc),
        datetime(2023, 1, 1, 1, 0, tzinfo=timezone.utc),
        datetime(2023, 1, 1, 3, 0, tzinfo=timezone.utc)
    ]
    df = pd.DataFrame(index=pd.DatetimeIndex(times, name='timestamp'))
    df['Open'] = 100.0
    df['High'] = 105.0
    df['Low'] = 95.0
    df['Close'] = 102.0
    return df

def test_deviation_calculation_accuracy(continuous_df: pd.DataFrame):
    calculator = IntradayDeviationCalculator(expected_tf_minutes=60)
    result = calculator.calculate(continuous_df.iloc[:10])
    
    assert 'openToHighPct' in result.columns
    assert 'openToLowPct' in result.columns
    assert 'closeToOpenPct' in result.columns
    
    assert np.isclose(result['openToHighPct'].iloc[0], 5.0)
    assert np.isclose(result['openToLowPct'].iloc[0], -5.0)
    assert np.isclose(result['closeToOpenPct'].iloc[0], 2.0)

def test_deviation_rejects_broken_continuity(broken_df: pd.DataFrame):
    calculator = IntradayDeviationCalculator(expected_tf_minutes=60)
    with pytest.raises(ValueError) as excinfo:
        calculator.calculate(broken_df)
    assert "rupture de continuité" in str(excinfo.value).lower()

def test_deviation_truncates_to_500(continuous_df: pd.DataFrame):
    calculator = IntradayDeviationCalculator(expected_tf_minutes=60)
    result = calculator.calculate(continuous_df)
    assert len(result) == 500
    assert result.index[-1] == continuous_df.index[-1]