import pytest
import pandas as pd
from feature_engineering.threshold_barrier_evaluator import ThresholdBarrierEvaluator

@pytest.fixture
def sample_price_data() -> pd.DataFrame:
    return pd.DataFrame({
        'Close': [100.0, 100.0, 100.0, 100.0, 100.0],
        'High': [101.0, 102.0, 105.0, 103.0, 101.0]
    })

def test_evaluator_computes_contingency(sample_price_data: pd.DataFrame):
    evaluator = ThresholdBarrierEvaluator()
    horizons = [1, 2]
    variations = [1.0, 5.0]

    result = evaluator.evaluate(sample_price_data, horizons, variations)

    assert 1 in result
    assert 1.0 in result[1]
    
    metrics = result[1][1.0]
    assert 'contingencyCountTrue' in metrics
    assert 'contingencyCountFalse' in metrics
    assert 'probability' in metrics

def test_evaluator_drops_nan_horizons(sample_price_data: pd.DataFrame):
    evaluator = ThresholdBarrierEvaluator()
    result = evaluator.evaluate(sample_price_data, [1], [2.0])
    
    metrics = result[1][2.0]
    assert metrics['contingencyCountTrue'] + metrics['contingencyCountFalse'] == 4

def test_evaluator_handles_empty_dataframe():
    evaluator = ThresholdBarrierEvaluator()
    result = evaluator.evaluate(pd.DataFrame(), [1], [1.0])
    assert result == {}