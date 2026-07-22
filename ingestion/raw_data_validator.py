import pandas as pd
import numpy as np
from typing import Tuple, List

class RawDataValidator:
    """
    Itération technique de validation vectorielle des données OHLCV.
    """
    
    MANDATORY_COLUMNS = {'Open', 'High', 'Low', 'Close', 'Volume'}
    EXPECTED_TIMEDELTA = pd.Timedelta(minutes=15)

    def validate(self, df: pd.DataFrame) -> Tuple[bool, List[str]]:
        """
        Valide la présence des colonnes obligatoires et journalise les discontinuités.
        
        Args:
            df (pd.DataFrame): DataFrame indexé par DatetimeIndex.
            
        Returns:
            Tuple[bool, List[str]]: État de validation bloquant et liste des messages de log.
        """
        logs: List[str] = []
        
        if not isinstance(df.index, pd.DatetimeIndex):
            logs.append("ERROR: L'index doit être un DatetimeIndex.")
            return False, logs

        missing_cols = self.MANDATORY_COLUMNS - set(df.columns)
        if missing_cols:
            logs.append(f"ERROR: Missing mandatory columns: {missing_cols}")
            return False, logs

        if df.empty:
            logs.append("WARNING: DataFrame is empty.")
            return True, logs

        self._check_time_gaps(df.index, logs)
        self._check_data_types(df, logs)

        return True, logs

    def _check_time_gaps(self, index: pd.DatetimeIndex, logs: List[str]) -> None:
        """Détecte et journalise les trous temporels supérieurs à la granularité attendue."""
        if len(index) < 2:
            return
            
        deltas = index.to_series().diff().iloc[1:]
        gaps = deltas[deltas != self.EXPECTED_TIMEDELTA]
        
        for timestamp, gap in gaps.items():
            logs.append(f"WARNING: Time gap detected at {timestamp}. Gap size: {gap}")

    def _check_data_types(self, df: pd.DataFrame, logs: List[str]) -> None:
        """Assure que les colonnes OHLCV sont de type numérique."""
        for col in self.MANDATORY_COLUMNS:
            if not pd.api.types.is_numeric_dtype(df[col]):
                logs.append(f"ERROR: Column {col} is not numeric.")