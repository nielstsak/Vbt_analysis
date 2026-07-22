import pytest
import pandas as pd
import numpy as np
from pathlib import Path
from analytics.statistical_aggregator import compile_empirical_probabilities
from analytics.matrix_combiner import combine_multidimensional_matrices
from presentation.chart_renderer import render_run_visualizations
from presentation.tabular_reporter import generate_markdown_summary_report
from data_management.storage_gateway import create_local_run_directory

@pytest.fixture
def sample_features_df() -> pd.DataFrame:
    """Génère un DataFrame d'exemples de features contenant des déviations et barrières."""
    data = {
        "dev_high": [0.01, 0.02, 0.015, 0.03],
        "dev_low": [-0.01, -0.015, -0.02, -0.01],
        "dev_close": [0.005, 0.01, -0.005, 0.02],
        "dev_f_high_2": [0.03, 0.04, np.nan, np.nan],
        "dev_f_low_2": [-0.02, -0.03, np.nan, np.nan],
        "dev_f_close_2": [0.02, 0.01, np.nan, np.nan],
        "barrier_up_h2_t1.5": [True, True, False, False],
        "barrier_down_h2_t1.5": [False, True, False, False]
    }
    dates = pd.date_range(start="2026-03-29 00:00:00", periods=4, freq="1h", tz="UTC")
    df = pd.DataFrame(data, index=dates)
    df.index.name = "timestamp"
    return df

def test_statistical_aggregator(sample_features_df: pd.DataFrame):
    # Agrégation avec un seuil minimal d'échantillon fixé à 3 pour vérifier la significativité
    summary = compile_empirical_probabilities(sample_features_df, min_sample_size=3)
    
    # 1. Validation de l'architecture de l'index
    assert list(summary.index.names) == ["metric", "horizon", "threshold"]
    
    # 2. Validation de la moyenne d'écart intraday (dev_high: [0.01, 0.02, 0.015, 0.03] -> moyenne = 0.01875)
    assert summary.loc[("dev_high", 0, 0.0)]["value"] == pytest.approx(0.01875)
    assert summary.loc[("dev_high", 0, 0.0)]["is_significant"] == True
    
    # 3. Validation des probabilités de barrières (barrier_up_h2_t1.5: 2 True / 4 Total -> probabilité = 0.5)
    assert summary.loc[("barrier_up", 2, 1.5)]["value"] == pytest.approx(0.5)
    assert summary.loc[("barrier_up", 2, 1.5)]["is_significant"] == True
    
    # 4. Validation des horizons futurs avec valeurs manquantes (dev_f_high_2: [0.03, 0.04, nan, nan] -> 2 échantillons)
    # L'indicateur is_significant doit être False car l'échantillon d'extrême prospectif (2) < min_sample_size (3)
    assert summary.loc[("dev_f_high", 2, 0.0)]["value"] == pytest.approx(0.035)
    assert summary.loc[("dev_f_high", 2, 0.0)]["is_significant"] == False

def test_matrix_combiner(tmp_path: Path, sample_features_df: pd.DataFrame):
    run_dir = create_local_run_directory(tmp_path, "run_combiner_test")
    
    df_1h = compile_empirical_probabilities(sample_features_df, min_sample_size=3)
    df_4h = df_1h.copy()  # Simulation d'un second timeframe
    
    aggregates = {
        "1h": df_1h,
        "4h": df_4h
    }
    
    combined = combine_multidimensional_matrices(aggregates, run_dir)
    
    # Validation du schéma d'index final fusionné (Gold)
    assert list(combined.index.names) == ["timeframe", "metric", "horizon", "threshold"]
    assert "1h" in combined.index.get_level_values("timeframe")
    assert "4h" in combined.index.get_level_values("timeframe")
    
    # Validation de l'écriture physique du fichier unifié Gold sur disque
    gold_file = run_dir / "data" / "gold_combined_metrics.parquet"
    assert gold_file.exists()

def test_chart_renderer(tmp_path: Path, sample_features_df: pd.DataFrame):
    run_dir = create_local_run_directory(tmp_path, "run_chart_test")
    
    df_1h = compile_empirical_probabilities(sample_features_df, min_sample_size=3)
    combined = combine_multidimensional_matrices({"1h": df_1h}, run_dir)
    
    charts_dir = render_run_visualizations(combined, run_dir)
    
    # Validation de la création et du contenu du dossier charts
    assert charts_dir.exists()
    assert (charts_dir / "heatmap_1h_up.png").exists()
    assert (charts_dir / "heatmap_1h_down.png").exists()

def test_tabular_reporter(tmp_path: Path, sample_features_df: pd.DataFrame):
    run_dir = create_local_run_directory(tmp_path, "run_report_test")
    
    df_1h = compile_empirical_probabilities(sample_features_df, min_sample_size=3)
    combined = combine_multidimensional_matrices({"1h": df_1h}, run_dir)
    
    report_file = generate_markdown_summary_report(combined, run_dir)
    
    # Validation de la présence physique et de la structure textuelle du fichier Markdown
    assert report_file.exists()
    content = report_file.read_text(encoding="utf-8")
    
    assert "# RAPPORT SYNTHÉTIQUE DES EXTRÊMES ET BARRIÈRES" in content
    assert "run_report_test" in content
    assert "1H" in content
    # Le reporter textuel traduit barrier_up et barrier_down par HAUSSIER et BAISSIER
    assert "HAUSSIER" in content
    assert "BAISSIER" in content