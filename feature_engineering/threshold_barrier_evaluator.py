import pandas as pd

def evaluate_threshold_barriers(silver_df: pd.DataFrame, analysis_horizon: int, threshold_pct: float) -> pd.DataFrame:
    """Évalue vectoriellement si les prix franchissent des barrières en pourcentage par rapport au prix de clôture.

    Args:
        silver_df (pd.DataFrame): DataFrame contenant les colonnes 'high', 'low', 'close'.
        analysis_horizon (int): Horizon de scan prospectif (de t à t+horizon).
        threshold_pct (float): Seuil de variation en pourcentage (ex: 1.5 pour 1.5%).

    Returns:
        pd.DataFrame: DataFrame enrichi des colonnes de franchissement booléen.
    """
    if silver_df.empty:
        raise ValueError("Impossible d'évaluer des barrières sur un DataFrame vide.")
    if analysis_horizon <= 0:
        raise ValueError(f"L'horizon doit être strictement positif. Obtenu : {analysis_horizon}")
    if threshold_pct <= 0.0:
        raise ValueError(f"Le seuil de variation doit être strictement supérieur à 0.0. Obtenu : {threshold_pct}")

    required_cols = {"high", "low", "close"}
    if not required_cols.issubset(silver_df.columns):
        raise ValueError(f"Colonnes requises manquantes. Requis : {required_cols}")

    df = silver_df.copy()
    close_prices = df["close"]

    # Inversion de l'ordre pour le calcul vectorisé des extrema futurs (de t à t+horizon)
    reversed_high = df["high"].iloc[::-1]
    reversed_low = df["low"].iloc[::-1]

    # Fenêtre glissante future de taille horizon+1 (incluant t)
    f_high_h = reversed_high.rolling(window=analysis_horizon + 1, min_periods=analysis_horizon + 1).max().iloc[::-1]
    f_low_h = reversed_low.rolling(window=analysis_horizon + 1, min_periods=analysis_horizon + 1).min().iloc[::-1]

    # Arrondi de tolérance aux flottants (8 décimales) pour fiabiliser les comparaisons strictes
    upper_barrier = (close_prices * (1.0 + threshold_pct / 100.0)).round(8)
    lower_barrier = (close_prices * (1.0 - threshold_pct / 100.0)).round(8)

    col_up = f"barrier_up_h{analysis_horizon}_t{threshold_pct}"
    col_down = f"barrier_down_h{analysis_horizon}_t{threshold_pct}"

    # Évaluation booléenne vectorisée
    df[col_up] = f_high_h.round(8) > upper_barrier
    df[col_down] = f_low_h.round(8) < lower_barrier

    # Forcer la valeur à False ou NaN si l'extrême prospectif est absent (proche de la fin de série)
    missing_mask = f_high_h.isna()
    df.loc[missing_mask, col_up] = False
    df.loc[missing_mask, col_down] = False

    return df