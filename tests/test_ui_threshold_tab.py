import pytest
from typing import Dict, Any
from presentation.ui.components.threshold_analysis_tab import ThresholdAnalysisTabController
from analytics.matrix_combiner import LocalMatrixFilter

@pytest.fixture
def sample_matrix() -> Dict[int, Dict[float, Dict[str, Any]]]:
    return {
        1: {1.0: {'contingencyCountTrue': 10, 'contingencyCountFalse': 90, 'probability': 10.0}},
        2: {2.0: {'contingencyCountTrue': 20, 'contingencyCountFalse': 80, 'probability': 20.0}}
    }

def test_controller_stores_raw_matrix(sample_matrix: Dict[int, Dict[float, Dict[str, Any]]]):
    filter_engine = LocalMatrixFilter()
    controller = ThresholdAnalysisTabController(filter_engine)
    
    controller.set_raw_matrix(sample_matrix)
    assert controller.is_matrix_loaded() is True

def test_controller_filters_matrix_locally(sample_matrix: Dict[int, Dict[float, Dict[str, Any]]]):
    filter_engine = LocalMatrixFilter()
    controller = ThresholdAnalysisTabController(filter_engine)
    controller.set_raw_matrix(sample_matrix)
    
    controller.update_filters(min_horizon=2, max_horizon=2, min_variation=2.0, max_variation=2.0)
    filtered = controller.get_filtered_matrix()
    
    assert 1 not in filtered
    assert 2 in filtered
    assert 2.0 in filtered[2]

def test_controller_extracts_hover_data(sample_matrix: Dict[int, Dict[float, Dict[str, Any]]]):
    filter_engine = LocalMatrixFilter()
    controller = ThresholdAnalysisTabController(filter_engine)
    controller.set_raw_matrix(sample_matrix)
    
    contingency = controller.handle_cell_hover(1, 1.0)
    assert contingency['contingencyCountTrue'] == 10
    assert contingency['contingencyCountFalse'] == 90

def test_controller_hover_invalid_cell_returns_zeros(sample_matrix: Dict[int, Dict[float, Dict[str, Any]]]):
    filter_engine = LocalMatrixFilter()
    controller = ThresholdAnalysisTabController(filter_engine)
    controller.set_raw_matrix(sample_matrix)
    
    contingency = controller.handle_cell_hover(99, 99.0)
    assert contingency['contingencyCountTrue'] == 0
    assert contingency['contingencyCountFalse'] == 0