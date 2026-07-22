import re
import pandas as pd
import numpy as np

def compile_empirical_probabilities(features_df: pd.DataFrame, min_sample_size: int = 30) -> pd.DataFrame:
    """Calcule les probabilités empiriques de franchissement et les statistiques descriptives des déviations.

    Args:
        features_df (pd.DataFrame): DataFrame enrichi contenant les déviations et drapeaux de barrières.
        min_sample_size (int): Seuil minimal de taille d'échantillon pour la significativité statistique.

    Returns:
        pd.DataFrame: DataFrame de synthèse statistique structuré en MultiIndex.
    """
    if features_df.empty:
        raise ValueError("Impossible d'agréger un jeu de données vide.")

    rows = []

    # 1. Analyse des statistiques descriptives pour les déviations intraday standards
    base_dev_cols = {"dev_high", "dev_low", "dev_close"}
    for col in base_dev_cols:
        if col in features_df.columns:
            series = features_df[col].dropna()
            count = len(series)
            if count > 0:
                rows.append({
                    "metric": col,
                    "horizon": 0,
                    "threshold": 0.0,
                    "value": float(series.mean()),
                    "sample_count": count,
                    "is_significant": count >= min_sample_size
                })

    # 2. Analyse des statistiques descriptives pour les déviations d'horizons futurs
    dev_future_pattern = re.compile(r"^dev_f_(high|low|close)_(\d+)$")
    for col in features_df.columns:
        match = dev_future_pattern.match(col)
        if match:
            metric_type, horizon_str = match.groups()
            series = features_df[col].dropna()
            count = len(series)
            if count > 0:
                rows.append({
                    "metric": f"dev_f_{metric_type}",
                    "horizon": int(horizon_str),
                    "threshold": 0.0,
                    "value": float(series.mean()),
                    "sample_count": count,
                    "is_significant": count >= min_sample_size
                })

    # 3. Calcul des probabilités de franchissement des barrières booléennes
    barrier_pattern = re.compile(r"^barrier_(up|down)_h(\d+)_t([\d\.]+)$")
    for col in features_df.columns:
        match = barrier_pattern.match(col)
        if match:
            direction, horizon_str, thresh_str = match.groups()
            series = features_df[col].dropna()
            count = len(series)
            if count > 0:
                # La probabilité est la somme des True divisée par le nombre d'éléments valides
                crossings = int(series.sum())
                probability = float(crossings / count) if count > 0 else 0.0
                
                rows.append({
                    "metric": f"barrier_{direction}",
                    "horizon": int(horizon_str),
                    "threshold": float(thresh_str),
                    "value": probability,
                    "sample_count": count,
                    "is_significant": count >= min_sample_size
                })

    if not rows:
        raise ValueError("Aucune colonne éligible pour l'agrégation statistique n'a été détectée.")

    # Création du DataFrame de synthèse
    summary_df = pd.DataFrame(rows)
    summary_df = summary_df.set_index(["metric", "horizon", "threshold"]).sort_index()
    return summary_df