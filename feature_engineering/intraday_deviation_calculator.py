import pandas as pd
import numpy as np

class IntradayDeviationCalculator:

    def __init__(self, expected_tf_minutes: int):
        self._expected_delta = pd.Timedelta(minutes=expected_tf_minutes)

    def calculate(self, df: pd.DataFrame) -> pd.DataFrame:
        if df.empty:
            return pd.DataFrame()

        self._validate_continuity(df)

        deviations = pd.DataFrame(index=df.index)
        
        deviations['openToHighPct'] = ((df['High'] - df['Open']) / df['Open']) * 100
        deviations['openToLowPct'] = ((df['Low'] - df['Open']) / df['Open']) * 100
        deviations['closeToOpenPct'] = ((df['Close'] - df['Open']) / df['Open']) * 100

        deviations = deviations.replace([np.inf, -np.inf], np.nan).dropna()

        return deviations.tail(500)

    def _validate_continuity(self, df: pd.DataFrame) -> None:
        if len(df) > 1:
            deltas = df.index.to_series().diff().iloc[1:]
            if not (deltas == self._expected_delta).all():
                raise ValueError("Rupture de continuité temporelle détectée dans l'index.")