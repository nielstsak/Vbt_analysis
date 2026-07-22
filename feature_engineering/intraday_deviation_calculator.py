import pandas as pd

def calculate_intraday_candle_deviations(silver_df: pd.DataFrame) -> pd.DataFrame:
    """Calcule les écarts relatifs d'un intervalle de prix intra-bougie par rapport à l'ouverture.

    Args:
        silver_df (pd.DataFrame): DataFrame contenant au moins les colonnes 'open', 'high', 'low', 'close'.

    Returns:
        pd.DataFrame: DataFrame enrichi des colonnes d'écarts intraday.
    """
    if silver_df.empty:
        raise ValueError("Impossible de calculer des déviations sur un DataFrame vide.")

    required_cols = {"open", "high", "low", "close"}
    if not required_cols.issubset(silver_df.columns):
        raise ValueError(f"Colonnes requises manquantes. Requis : {required_cols}")

    df = silver_df.copy()

    # Protection contre la division par zéro ou prix aberrants négatifs
    open_prices = df["open"].copy()
    open_prices = open_prices.clip(lower=1e-8)

    # Calcul vectorisé des déviations intraday
    df["dev_high"] = (df["high"] / open_prices) - 1.0
    df["dev_low"] = (df["low"] / open_prices) - 1.0
    df["dev_close"] = (df["close"] / open_prices) - 1.0

    return df