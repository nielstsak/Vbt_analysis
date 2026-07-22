import pandas as pd
import numpy as np
from typing import Dict

class StatisticalAggregator:

    def aggregate(self, df: pd.DataFrame) -> Dict[str, Dict[str, str]]:
        result = {}
        if df.empty:
            return result

        for col in df.columns:
            series = df[col].replace([np.inf, -np.inf], np.nan).dropna()
            n = len(series)

            if n == 0:
                continue

            stats = {
                'mean': series.mean(),
                'variance': series.var(ddof=1) if n > 1 else 0.0,
                'min': series.min(),
                'q1': series.quantile(0.25),
                'median': series.median(),
                'q3': series.quantile(0.75),
                'max': series.max(),
                'skewness': series.skew() if n > 2 else 0.0,
                'kurtosis': series.kurt() if n > 3 else 0.0
            }

            result[col] = {
                k: f"{float(v):.6f}" if not pd.isna(v) else "0.000000" 
                for k, v in stats.items()
            }

        return result