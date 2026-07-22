import pandas as pd
from transformation.symbol_isolation_enforcer import SymbolIsolationEnforcer

class TimeframeResampler:
    
    AUTHORIZED_TIMEFRAMES = {"30min", "45min", "1h", "1h30min", "2h", "4h", "6h"}

    def __init__(self, isolation_enforcer: SymbolIsolationEnforcer):
        self._enforcer = isolation_enforcer

    def resample(self, df: pd.DataFrame, target_tf: str, symbol: str) -> pd.DataFrame:
        self._enforcer.validate_context(symbol)
        
        tf_pandas = target_tf.replace('m', 'min') if 'min' not in target_tf and 'm' in target_tf else target_tf
        
        if tf_pandas not in self.AUTHORIZED_TIMEFRAMES:
            raise ValueError(f"Timeframe {target_tf} is not authorized.")

        if not isinstance(df.index, pd.DatetimeIndex):
            raise TypeError("Index must be a tz-aware DatetimeIndex.")

        aggregation_dict = {
            'Open': 'first',
            'High': 'max',
            'Low': 'min',
            'Close': 'last',
            'Volume': 'sum'
        }

        resampled_df = df.resample(tf_pandas).agg(aggregation_dict)
        resampled_df.dropna(inplace=True)
        
        return resampled_df