from typing import Dict, Any
from analytics.matrix_combiner import LocalMatrixFilter

class ThresholdAnalysisTabController:
    
    def __init__(self, matrix_filter: LocalMatrixFilter):
        self._filter = matrix_filter
        self._raw_matrix: Dict[int, Dict[float, Dict[str, Any]]] = {}
        self._filtered_matrix: Dict[int, Dict[float, Dict[str, Any]]] = {}
        self._min_horizon: int = 1
        self._max_horizon: int = 50
        self._min_variation: float = 0.1
        self._max_variation: float = 10.0

    def set_raw_matrix(self, raw_matrix: Dict[int, Dict[float, Dict[str, Any]]]) -> None:
        self._raw_matrix = raw_matrix
        self._apply_filters()

    def is_matrix_loaded(self) -> bool:
        return len(self._raw_matrix) > 0

    def update_filters(
        self, 
        min_horizon: int, 
        max_horizon: int, 
        min_variation: float, 
        max_variation: float
    ) -> None:
        self._min_horizon = min_horizon
        self._max_horizon = max_horizon
        self._min_variation = min_variation
        self._max_variation = max_variation
        self._apply_filters()

    def get_filtered_matrix(self) -> Dict[int, Dict[float, Dict[str, Any]]]:
        return self._filtered_matrix

    def handle_cell_hover(self, horizon: int, variation: float) -> Dict[str, int]:
        try:
            return self._filter.extract_contingency(self._raw_matrix, horizon, variation)
        except KeyError:
            return {
                'contingencyCountTrue': 0,
                'contingencyCountFalse': 0
            }

    def _apply_filters(self) -> None:
        if not self._raw_matrix:
            self._filtered_matrix = {}
            return
            
        self._filtered_matrix = self._filter.filter_matrix(
            self._raw_matrix,
            self._min_horizon,
            self._max_horizon,
            self._min_variation,
            self._max_variation
        )