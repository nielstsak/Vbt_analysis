import os
import json
from pathlib import Path
import pandas as pd
import pytest
from data_management.storage_gateway import (
    create_local_run_directory,
    write_parquet_atomic,
    read_parquet,
    serialize_run_artifact
)
from data_management.partition_manager import (
    resolve_run_partition_path,
    scan_run_directory_for_dashboard,
    manage_data_compaction
)

@pytest.fixture
def sample_df() -> pd.DataFrame:
    """Génère un DataFrame d'exemple typé pour les assertions de stockage."""
    data = {
        "open": [100.0, 101.0, 102.0],
        "high": [102.0, 103.0, 104.0],
        "low": [99.0, 100.0, 101.0],
        "close": [101.0, 102.0, 103.5],
        "volume": [1000.0, 1500.0, 1200.0]
    }
    dates = pd.date_range(start="2026-03-29 00:00:00", periods=3, freq="15min", tz="UTC")
    df = pd.DataFrame(data, index=dates)
    df.index.name = "timestamp"
    return df

def test_create_local_run_directory(tmp_path: Path):
    run_id = "run_test_001"
    run_dir = create_local_run_directory(tmp_path, run_id)
    
    assert run_dir.exists()
    assert (run_dir / "data").exists()
    assert (run_dir / "charts").exists()
    assert run_dir.name == run_id

def test_write_parquet_atomic_success(tmp_path: Path, sample_df: pd.DataFrame):
    target_file = tmp_path / "output.parquet"
    success = write_parquet_atomic(sample_df, target_file)
    
    assert success is True
    assert target_file.exists()
    
    # Lecture de contrôle
    loaded_df = pd.read_parquet(target_file)
    assert len(loaded_df) == 3
    assert list(loaded_df.columns) == ["open", "high", "low", "close", "volume"]

def test_write_parquet_atomic_empty_df_raises_error(tmp_path: Path):
    target_file = tmp_path / "output.parquet"
    empty_df = pd.DataFrame()
    
    with pytest.raises(ValueError, match="Le DataFrame fourni pour la sérialisation est vide."):
        write_parquet_atomic(empty_df, target_file)

def test_read_parquet_missing_file_raises_error():
    non_existent = Path("non_existent_file.parquet")
    with pytest.raises(FileNotFoundError):
        read_parquet(non_existent)

def test_serialize_run_artifact(tmp_path: Path, sample_df: pd.DataFrame):
    run_dir = create_local_run_directory(tmp_path, "run_test_serialize")
    filepath = serialize_run_artifact(sample_df, run_dir, "test_file")
    
    assert filepath.exists()
    assert filepath.suffix == ".parquet"
    assert filepath.name == "test_file.parquet"

def test_resolve_run_partition_path(tmp_path: Path):
    run_dir = tmp_path / "runs" / "run_partition_test"
    resolved = resolve_run_partition_path(run_dir, "ETHUSDT ", " 1h ", " base_analysis ")
    
    expected_path = run_dir / "data" / "base_analysis" / "symbol=ETHUSDT" / "timeframe=1h"
    assert resolved == expected_path

def test_resolve_run_partition_path_invalid_phase_raises_error(tmp_path: Path):
    run_dir = tmp_path / "runs" / "run_partition_test"
    with pytest.raises(ValueError, match="Phase d'exécution non valide"):
        resolve_run_partition_path(run_dir, "BTCUSDT", "15m", "invalid_phase")

def test_scan_run_directory_for_dashboard(tmp_path: Path, sample_df: pd.DataFrame):
    run_dir = create_local_run_directory(tmp_path, "run_dashboard_scan")
    
    # Création du manifest simulé
    manifest_data = {"run_id": "run_dashboard_scan", "status": "completed"}
    with open(run_dir / "run_manifest.json", "w", encoding="utf-8") as f:
        json.dump(manifest_data, f)
        
    # Ecriture d'artefacts factices
    raw_path = resolve_run_partition_path(run_dir, "BTCUSDT", "15m", "raw")
    write_parquet_atomic(sample_df, raw_path / "data.parquet")
    
    # Ecriture d'un graphique factice
    charts_dir = run_dir / "charts"
    chart_file = charts_dir / "heatmap.png"
    chart_file.write_text("dummy_image_data")
    
    metadata = scan_run_directory_for_dashboard(run_dir)
    
    assert metadata["run_id"] == "run_dashboard_scan"
    assert metadata["status"] == "completed"
    assert len(metadata["artifacts"]["raw"]) == 1
    assert "heatmap.png" in metadata["charts"][0]

def test_manage_data_compaction(tmp_path: Path, sample_df: pd.DataFrame):
    partition_dir = tmp_path / "compaction_test"
    partition_dir.mkdir()
    
    # Ecriture de deux fichiers fragmentés distincts
    df_part1 = sample_df.iloc[[0]]
    df_part2 = sample_df.iloc[[1, 2]]
    
    df_part1.to_parquet(partition_dir / "part1.parquet")
    df_part2.to_parquet(partition_dir / "part2.parquet")
    
    initial_files = list(partition_dir.glob("*.parquet"))
    assert len(initial_files) == 2
    
    # Compaction
    files_count = manage_data_compaction(partition_dir)
    assert files_count == 1
    
    compacted_files = list(partition_dir.glob("*.parquet"))
    assert len(compacted_files) == 1
    assert compacted_files[0].name == "compacted_data.parquet"
    
    # Restauration de contrôle de la continuité des données
    compacted_df = pd.read_parquet(compacted_files[0])
    assert len(compacted_df) == 3