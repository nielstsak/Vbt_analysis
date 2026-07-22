import pytest
from typing import Dict, Any
from analytics.matrix_combiner import LocalMatrixFilter

@pytest.fixture
def sample_raw_matrix() -> Dict[int, Dict[float, Dict[str, Any]]]:
    return {
        1: {
            1.0: {'contingencyCountTrue': 10, 'contingencyCountFalse': 90, 'probability': 10.0},
            5.0: {'contingencyCountTrue': 50, 'contingencyCountFalse': 50, 'probability': 50.0}
        },
        5: {
            1.0: {'contingencyCountTrue': 20, 'contingencyCountFalse': 80, 'probability': 20.0},
            5.0: {'contingencyCountTrue': 60, 'contingencyCountFalse': 40, 'probability': 60.0}
        },
        10: {
            1.0: {'contingencyCountTrue': 30, 'contingencyCountFalse': 70, 'probability': 30.0},
            5.0: {'contingencyCountTrue': 70, 'contingencyCountFalse': 30, 'probability': 70.0}
        }
    }

def test_filter_matrix_truncates_horizons_and_variations(sample_raw_matrix: Dict[int, Dict[float, Dict[str, Any]]]):
    filter_engine = LocalMatrixFilter()
    
    result = filter_engine.filter_matrix(
        raw_matrix=sample_raw_matrix,
        min_horizon=2,
        max_horizon=6,
        min_variation=2.0,
        max_variation=6.0
    )
    
    assert 1 not in result
    assert 10 not in result
    assert 5 in result
    
    assert 1.0 not in result[5]
    assert 5.0 in result[5]
    
    assert result[5][5.0]['probability'] == 60.0
    assert result[5][5.0]['contingencyCountTrue'] == 60

def test_filter_matrix_handles_empty_input():
    filter_engine = LocalMatrixFilter()
    result = filter_engine.filter_matrix({}, 1, 10, 1.0, 5.0)
    assert result == {}

def test_extract_contingency_returns_counts(sample_raw_matrix: Dict[int, Dict[float, Dict[str, Any]]]):
    filter_engine = LocalMatrixFilter()
    
    contingency = filter_engine.extract_contingency(sample_raw_matrix, 5, 1.0)
    
    assert contingency['contingencyCountTrue'] == 20
    assert contingency['contingencyCountFalse'] == 80

def test_extract_contingency_raises_key_error_on_invalid_cell(sample_raw_matrix: Dict[int, Dict[float, Dict[str, Any]]]):
    filter_engine = LocalMatrixFilter()
    
    with pytest.raises(KeyError):
        filter_engine.extract_contingency(sample_raw_matrix, 5, 99.0)