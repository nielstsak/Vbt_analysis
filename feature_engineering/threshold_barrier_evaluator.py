import pandas as pd
import numpy as np
from typing import List, Dict, Any

class ThresholdBarrierEvaluator:
    
    def evaluate(
        self, 
        df: pd.DataFrame, 
        horizons: List[int], 
        variations: List[float]
    ) -> Dict[int, Dict[float, Dict[str, Any]]]:
        if df.empty or 'Close' not in df.columns or 'High' not in df.columns:
            return {}

        results: Dict[int, Dict[float, Dict[str, Any]]] = {}
        close_prices = df['Close'].values

        for horizon in horizons:
            results[horizon] = {}
            future_highs = df['High'].shift(-horizon).values
            valid_mask = ~np.isnan(future_highs)
            
            valid_close = close_prices[valid_mask]
            valid_future_highs = future_highs[valid_mask]
            total_valid = len(valid_close)

            for variation in variations:
                if total_valid == 0:
                    results[horizon][variation] = {
                        'contingencyCountTrue': 0,
                        'contingencyCountFalse': 0,
                        'probability': 0.0
                    }
                    continue

                threshold = valid_close * (1.0 + (variation / 100.0))
                condition_met = valid_future_highs >= threshold
                
                count_true = int(np.sum(condition_met))
                count_false = int(total_valid - count_true)
                probability = float((count_true / total_valid) * 100.0)

                results[horizon][variation] = {
                    'contingencyCountTrue': count_true,
                    'contingencyCountFalse': count_false,
                    'probability': probability
                }

        return results