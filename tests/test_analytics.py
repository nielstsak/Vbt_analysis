import pytest
import pandas as pd
import numpy as np
from analytics.statistical_aggregator import StatisticalAggregator

@pytest.fixture
def sample_deviations() -> pd.DataFrame:
    return pd.DataFrame({
        'openToHighPct': [1.0, 2.0, 3.0, 4.0, 5.0],
        'openToLowPct': [-1.0, -2.0, -3.0, -4.0, -5.0]
    })

@pytest.fixture
def short_deviations() -> pd.DataFrame:
    return pd.DataFrame({
        'openToHighPct': [2.5]
    })

def test_statistical_aggregation_format_and_values(sample_deviations: pd.DataFrame):
    aggregator = StatisticalAggregator()
    result = aggregator.aggregate(sample_deviations)
    
    assert 'openToHighPct' in result
    stats_high = result['openToHighPct']
    
    assert stats_high['mean'] == '3.000000'
    assert stats_high['min'] == '1.000000'
    assert stats_high['median'] == '3.000000'
    assert stats_high['max'] == '5.000000'
    assert stats_high['variance'] == '2.500000'
    assert stats_high['q1'] == '2.000000'
    assert stats_high['q3'] == '4.000000'

def test_statistical_aggregation_handles_insufficient_data(short_deviations: pd.DataFrame):
    aggregator = StatisticalAggregator()
    result = aggregator.aggregate(short_deviations)
    
    stats = result['openToHighPct']
    assert stats['mean'] == '2.500000'
    assert stats['variance'] == '0.000000'
    assert stats['skewness'] == '0.000000'
    assert stats['kurtosis'] == '0.000000'

def test_statistical_aggregation_empty_df():
    aggregator = StatisticalAggregator()
    result = aggregator.aggregate(pd.DataFrame())
    assert result == {}