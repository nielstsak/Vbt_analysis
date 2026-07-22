import pandas as pd
from pathlib import Path
from typing import Dict
from data_management.storage_gateway import write_parquet_atomic

def combine_multidimensional_matrices(aggregates: Dict[str, pd.DataFrame], run_dir: Path) -> pd.DataFrame:
    """Fusionne les matrices statistiques multi-timeframes dans un DataFrame unifié et le persiste sur disque.

    Args:
        aggregates (Dict[str, pd.DataFrame]): Dictionnaire associant chaque timeframe à son DataFrame de synthèse.
        run_dir (Path): Chemin physique du dossier de run actif.

    Returns:
        pd.DataFrame: Matrice globale fusionnée avec Index multi-niveaux.
    """
    if not aggregates:
        raise ValueError("Le dictionnaire d'agrégats fourni pour la fusion est vide.")

    combined_list = []
    for tf, df in aggregates.items():
        if df.empty:
            continue
        # Réinitialisation de l'index pour injecter proprement le timeframe
        temp_df = df.reset_index()
        temp_df.insert(0, "timeframe", tf.strip().lower())
        combined_list.append(temp_df)

    if not combined_list:
        raise ValueError("Tous les DataFrame d'agrégats fournis sont vides.")

    # Concaténation globale
    combined_df = pd.concat(combined_list, axis=0)
    
    # Restructuration du MultiIndex
    combined_df = combined_df.set_index(["timeframe", "metric", "horizon", "threshold"]).sort_index()

    # Persistance de la couche unifiée Gold de l'analyse dans le dossier du run
    gold_target_file = run_dir / "data" / "gold_combined_metrics.parquet"
    write_parquet_atomic(combined_df, gold_target_file)

    return combined_df