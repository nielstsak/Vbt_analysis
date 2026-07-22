import json
from pathlib import Path
from typing import Dict, Any, List
import pandas as pd

def resolve_run_partition_path(run_dir: Path, symbol: str, timeframe: str, phase: str) -> Path:
    """Résout le chemin physique d'une partition de données à l'intérieur d'un run spécifié.

    Args:
        run_dir (Path): Répertoire racine du run actif.
        symbol (str): Symbole du marché traité (ex: BTCUSDT).
        timeframe (str): Horizon temporel (ex: 1h).
        phase (str): Phase d'analyse liée aux couches Lakehouse (ex: bronze, silver, gold).

    Returns:
        Path: Le chemin standardisé du dossier de partition.
    """
    cleaned_symbol = symbol.strip().upper()
    cleaned_tf = timeframe.strip().lower()
    cleaned_phase = phase.strip().lower()
    
    allowed_phases = {"raw", "resampled", "base_analysis", "threshold_analysis"}
    if cleaned_phase not in allowed_phases:
        raise ValueError(f"Phase d'exécution non valide : '{cleaned_phase}'. Valeurs admises : {allowed_phases}")
        
    resolved_path = run_dir / "data" / cleaned_phase / f"symbol={cleaned_symbol}" / f"timeframe={cleaned_tf}"
    return resolved_path

def scan_run_directory_for_dashboard(run_dir: Path) -> Dict[str, Any]:
    """Analyse l'intégralité d'un répertoire de run pour construire le manifest descriptif.

    Args:
        run_dir (Path): Le dossier de run à inspecter.

    Returns:
        Dict[str, Any]: Un dictionnaire de métadonnées structurées exploitable par le dashboard.
    """
    if not run_dir.exists():
        raise FileNotFoundError(f"Le dossier de run spécifié n'existe pas : {run_dir}")
        
    manifest_path = run_dir / "run_manifest.json"
    metadata: Dict[str, Any] = {}
    
    if manifest_path.exists():
        try:
            with open(manifest_path, "r", encoding="utf-8") as f:
                metadata = json.load(f)
        except Exception:
            metadata = {"run_id": run_dir.name, "status": "corrupted_metadata"}
    else:
        metadata = {"run_id": run_dir.name, "status": "untracked"}

    artifacts: Dict[str, List[str]] = {
        "raw": [],
        "resampled": [],
        "base_analysis": [],
        "threshold_analysis": []
    }
    
    data_dir = run_dir / "data"
    if data_dir.exists():
        for file_path in data_dir.glob("**/*.parquet"):
            # Identification de la phase par rapport au chemin relatif
            parts = file_path.relative_to(data_dir).parts
            if parts:
                phase_name = parts[0]
                if phase_name in artifacts:
                    artifacts[phase_name].append(str(file_path.relative_to(run_dir)))

    charts: List[str] = []
    charts_dir = run_dir / "charts"
    if charts_dir.exists():
        for img_path in charts_dir.glob("**/*.*"):
            if img_path.suffix.lower() in {".png", ".svg", ".jpg", ".jpeg"}:
                charts.append(str(img_path.relative_to(run_dir)))

    metadata["artifacts"] = artifacts
    metadata["charts"] = charts
    return metadata

def manage_data_compaction(partition_dir: Path, target_file_size_mb: int = 128) -> int:
    """Regroupe les micro-fichiers Parquet d'une partition pour optimiser les performances de lecture.

    Args:
        partition_dir (Path): Répertoire cible à compacter.
        target_file_size_mb (int): Taille cible indicative des fichiers résultants.

    Returns:
        int: Nombre de fichiers après compaction.
    """
    if not partition_dir.exists():
        return 0
        
    file_list = list(partition_dir.glob("*.parquet"))
    if len(file_list) <= 1:
        return len(file_list)
        
    dfs = []
    for f in file_list:
        try:
            dfs.append(pd.read_parquet(f, engine="pyarrow"))
        except Exception:
            continue
            
    if not dfs:
        return 0
        
    combined_df = pd.concat(dfs, axis=0).sort_index()
    # Suppression sécurisée des anciens fichiers fragmentés
    for f in file_list:
        f.unlink()
        
    compaction_path = partition_dir / "compacted_data.parquet"
    combined_df.to_parquet(compaction_path, engine="pyarrow", compression="snappy")
    return 1