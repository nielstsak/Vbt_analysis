import os
import shutil
import tempfile
from pathlib import Path
from typing import Optional, List
import pandas as pd

def create_local_run_directory(workspace_root: Path, run_id: str) -> Path:
    """Crée une structure de répertoires isolée pour le stockage d'un run spécifique.

    Args:
        workspace_root (Path): Chemin racine de l'espace de travail.
        run_id (str): Identifiant unique du run en cours d'exécution.

    Returns:
        Path: Le chemin racine du run créé.
    """
    run_dir = workspace_root / "runs" / run_id
    (run_dir / "data").mkdir(parents=True, exist_ok=True)
    (run_dir / "charts").mkdir(parents=True, exist_ok=True)
    return run_dir

def write_parquet_atomic(df: pd.DataFrame, target_path: Path, partition_cols: Optional[List[str]] = None) -> bool:
    """Écrit un DataFrame au format Parquet de manière atomique.

    Args:
        df (pd.DataFrame): Le DataFrame à persister.
        target_path (Path): Le chemin final du fichier cible.
        partition_cols (Optional[List[str]]): Colonnes à utiliser pour le partitionnement.

    Returns:
        bool: True si l'écriture a été finalisée sans erreur.
    """
    if df.empty:
        raise ValueError("Le DataFrame fourni pour la sérialisation est vide.")
    
    target_path.parent.mkdir(parents=True, exist_ok=True)
    
    # Écriture atomique via un fichier temporaire sur le même volume physique
    dir_name = target_path.parent
    fd, temp_file_path = tempfile.mkstemp(suffix=".tmp", dir=dir_name)
    os.close(fd)
    
    try:
        if partition_cols:
            # En cas de partitionnement, pyarrow gère la structure des répertoires
            df.to_parquet(path=str(dir_name), partition_cols=partition_cols, engine="pyarrow", index=True)
            if os.path.exists(temp_file_path):
                os.remove(temp_file_path)
        else:
            df.to_parquet(temp_file_path, engine="pyarrow", index=True, compression="snappy")
            os.replace(temp_file_path, target_path)
        return True
    except Exception as e:
        if os.path.exists(temp_file_path):
            os.remove(temp_file_path)
        raise IOError(f"Échec de l'écriture atomique sur le disque : {str(e)}")

def read_parquet(source_path: Path, columns_filter: Optional[List[str]] = None) -> pd.DataFrame:
    """Lit un fichier Parquet en appliquant une projection de colonnes optionnelle.

    Args:
        source_path (Path): Le chemin du fichier Parquet source.
        columns_filter (Optional[List[str]]): Liste sélective des colonnes à charger en mémoire.

    Returns:
        pd.DataFrame: DataFrame contenant les données chargées.
    """
    if not source_path.exists():
        raise FileNotFoundError(f"Le fichier source Parquet est introuvable : {source_path}")
    
    try:
        df = pd.read_parquet(source_path, columns=columns_filter, engine="pyarrow")
        return df
    except Exception as e:
        raise IOError(f"Impossible de lire le fichier Parquet : {str(e)}")

def serialize_run_artifact(df: pd.DataFrame, run_dir: Path, filename: str) -> Path:
    """Persiste un jeu de données analytique dans le répertoire data du run spécifié.

    Args:
        df (pd.DataFrame): DataFrame analytique à persister.
        run_dir (Path): Chemin racine du run.
        filename (str): Nom du fichier cible (doit se terminer par .parquet).

    Returns:
        Path: Le chemin complet du fichier stocké sur le disque.
    """
    if not filename.endswith(".parquet"):
        filename = f"{filename}.parquet"
    
    target_path = run_dir / "data" / filename
    write_parquet_atomic(df, target_path)
    return target_path