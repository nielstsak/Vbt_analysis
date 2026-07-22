import pandas as pd
from typing import List, Dict, Any, Tuple

class RawDataValidator:
    def __init__(self, timeframe_minutes: int = 15):
        self.timeframe_minutes = timeframe_minutes
        self.expected_delta = pd.Timedelta(minutes=timeframe_minutes)

    def validate(self, raw_data: List[Dict[str, Any]]) -> Tuple[bool, List[str]]:
        logs = []
        if not raw_data:
            return False, ["[ERROR] [raw_data_validator] : Dataset vide. Acquisition rejetée."]

        try:
            df = pd.DataFrame(raw_data)
            
            required_cols = {'timestamp', 'open', 'high', 'low', 'close', 'volume'}
            if not required_cols.issubset(df.columns):
                missing = required_cols - set(df.columns)
                return False, [f"[ERROR] [raw_data_validator] : Champs obligatoires manquants {missing}"]

            df['timestamp'] = pd.to_datetime(df['timestamp'], utc=True)
            df = df.sort_values(by='timestamp').reset_index(drop=True)

            numeric_cols = ['open', 'high', 'low', 'close']
            if (df[numeric_cols] < 0).any().any():
                logs.append("[ERROR] [raw_data_validator] : Prix négatif détecté dans la matrice.")

            inconsistent_hl = df[df['high'] < df['low']]
            if not inconsistent_hl.empty:
                logs.append(f"[ERROR] [raw_data_validator] : Incohérence High/Low identifiée sur {len(inconsistent_hl)} occurrences.")

            inconsistent_bounds = df[(df['high'] < df['open']) | (df['high'] < df['close']) | (df['low'] > df['open']) | (df['low'] > df['close'])]
            if not inconsistent_bounds.empty:
                logs.append(f"[ERROR] [raw_data_validator] : Prix Open/Close extra-bornes (hors limites High/Low) sur {len(inconsistent_bounds)} occurrences.")

            time_diffs = df['timestamp'].diff().dropna()
            gaps = time_diffs[time_diffs != self.expected_delta]
            
            if not gaps.empty:
                logs.append(f"[ERROR] [raw_data_validator] : Trou de données détecté ({len(gaps)} sauts temporels isolés).")

            is_valid = len(logs) == 0
            return is_valid, logs

        except Exception as e:
            return False, [f"[ERROR] [raw_data_validator] : Interruption critique du moteur de validation - {str(e)}"]