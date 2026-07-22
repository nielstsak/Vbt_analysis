import pandas as pd

def generate_rolling_horizon_metrics(silver_df: pd.DataFrame, analysis_horizon: int) -> pd.DataFrame:
    """Calcule vectoriellement les extrêmes et clôtures futurs d'horizons glissants par rapport à l'ouverture courante.

    Args:
        silver_df (pd.DataFrame): DataFrame contenant les colonnes 'open', 'high', 'low', 'close'.
        analysis_horizon (int): Nombre de bougies futures à scanner (n).

    Returns:
        pd.DataFrame: DataFrame enrichi des extrema d'horizons futurs et de leurs déviations associées.
    """
    if silver_df.empty:
        raise ValueError("Impossible de calculer des extrema futurs sur un DataFrame vide.")
    if analysis_horizon <= 0:
        raise ValueError(f"L'horizon d'analyse doit être un entier strictement positif. Obtenu : {analysis_horizon}")

    required_cols = {"open", "high", "low", "close"}
    if not required_cols.issubset(silver_df.columns):
        raise ValueError(f"Colonnes requises manquantes. Requis : {required_cols}")

    df = silver_df.copy()
    open_prices = df["open"].clip(lower=1e-8)

    # Inversion de l'ordre pour exécuter un rolling prospectif (future lookahead) vectorisé
    reversed_high = df["high"].iloc[::-1]
    reversed_low = df["low"].iloc[::-1]

    for n in range(1, analysis_horizon + 1):
        # Rolling glissant de taille n+1 (incluant t jusqu'à t+n)
        f_high = reversed_high.rolling(window=n + 1, min_periods=n + 1).max().iloc[::-1]
        f_low = reversed_low.rolling(window=n + 1, min_periods=n + 1).min().iloc[::-1]
        f_close = df["close"].shift(-n)

        # Enregistrement des valeurs absolues d'extrêmes
        df[f"f_high_{n}"] = f_high
        df[f"f_low_{n}"] = f_low
        df[f"f_close_{n}"] = f_close

        # Calcul des déviations relatives par rapport à l'ouverture à l'instant t
        df[f"dev_f_high_{n}"] = (f_high / open_prices) - 1.0
        df[f"dev_f_low_{n}"] = (f_low / open_prices) - 1.0
        df[f"dev_f_close_{n}"] = (f_close / open_prices) - 1.0

    return df