import pytest
from typing import Dict
from presentation.tabular_reporter import TabularReporter

@pytest.fixture
def sample_stats_payload() -> Dict[str, Dict[str, str]]:
    return {
        'openToHighPct': {
            'mean': '3.000000',
            'variance': '2.500000',
            'min': '1.000000'
        },
        'openToLowPct': {
            'mean': '-3.000000',
            'variance': '1.500000',
            'min': '-5.000000'
        }
    }

def test_generate_stats_table_transposes_correctly(sample_stats_payload: Dict[str, Dict[str, str]]):
    reporter = TabularReporter()
    grid_data = reporter.generate_stats_table(sample_stats_payload)
    
    assert len(grid_data) == 3
    
    mean_row = next(row for row in grid_data if row['metric'] == 'mean')
    assert mean_row['openToHighPct'] == '3.000000'
    assert mean_row['openToLowPct'] == '-3.000000'

    min_row = next(row for row in grid_data if row['metric'] == 'min')
    assert min_row['openToHighPct'] == '1.000000'
    assert min_row['openToLowPct'] == '-5.000000'

def test_generate_stats_table_empty_payload():
    reporter = TabularReporter()
    assert reporter.generate_stats_table({}) == []

def test_generate_contingency_table():
    reporter = TabularReporter()
    raw_contingency = {
        'contingencyCountTrue': 150,
        'contingencyCountFalse': 50
    }
    
    grid_data = reporter.generate_contingency_table(raw_contingency)
    
    assert len(grid_data) == 2
    assert grid_data[0]['outcome'] == 'True'
    assert grid_data[0]['count'] == 150
    assert grid_data[1]['outcome'] == 'False'
    assert grid_data[1]['count'] == 50