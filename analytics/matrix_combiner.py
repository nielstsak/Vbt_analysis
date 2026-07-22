from typing import Dict, Any

class LocalMatrixFilter:
    
    def filter_matrix(
        self,
        raw_matrix: Dict[int, Dict[float, Dict[str, Any]]],
        min_horizon: int,
        max_horizon: int,
        min_variation: float,
        max_variation: float
    ) -> Dict[int, Dict[float, Dict[str, Any]]]:
        filtered_matrix: Dict[int, Dict[float, Dict[str, Any]]] = {}
        
        for horizon, variations in raw_matrix.items():
            if min_horizon <= horizon <= max_horizon:
                filtered_matrix[horizon] = {}
                
                for var_pct, metrics in variations.items():
                    if min_variation <= var_pct <= max_variation:
                        filtered_matrix[horizon][var_pct] = metrics
                        
        return filtered_matrix

    def extract_contingency(
        self,
        raw_matrix: Dict[int, Dict[float, Dict[str, Any]]],
        horizon: int,
        variation: float
    ) -> Dict[str, int]:
        target_horizon = raw_matrix.get(horizon)
        if target_horizon is None:
            raise KeyError(f"Horizon {horizon} absent de la matrice.")
            
        target_cell = target_horizon.get(variation)
        if target_cell is None:
            raise KeyError(f"Variation {variation} absente pour l'horizon {horizon}.")
            
        return {
            'contingencyCountTrue': int(target_cell['contingencyCountTrue']),
            'contingencyCountFalse': int(target_cell['contingencyCountFalse'])
        }