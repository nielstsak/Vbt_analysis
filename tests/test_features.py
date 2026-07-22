import pytest
import pandas as pd
import numpy as np
from feature_engineering.intraday_deviation_calculator import calculate_intraday_candle_deviations
from feature_engineering.rolling_extremum_engine import generate_rolling_horizon_metrics
from feature_engineering.threshold_barrier_evaluator import evaluate_threshold_barriers

@pytest.fixture
def dummy_silver_df() -> pd.DataFrame:
    """Génère un petit DataFrame propre pour valider les calculs mathématiques."""
    data = {
        "open": [100.0, 105.0, 110.0, 108.0, 102.0],
        "high": [102.0, 112.0, 115.0, 109.0, 104.0],
        "low": [98.0, 103.0, 108.0, 101.0, 99.0],
        "close": [101.0, 109.0, 108.0, 103.0, 103.0]
    }
    dates = pd.date_range(start="2026-03-29 00:00:00", periods=5, freq="1h", tz="UTC")
    df = pd.DataFrame(data, index=dates)
    df.index.name = "timestamp"
    return df

def test_intraday_deviation_calculator(dummy_silver_df: pd.DataFrame):
    df = calculate_intraday_candle_deviations(dummy_silver_df)
    
    # Validation du premier élément indexé (open=100.0, high=102.0, low=98.0, close=101.0)
    assert df["dev_high"].iloc[0] == pytest.approx(0.02)
    assert df["dev_low"].iloc[0] == pytest.approx(-0.02)
    assert df["dev_close"].iloc[0] == pytest.approx(0.01)

def test_rolling_extremum_engine(dummy_silver_df: pd.DataFrame):
    horizon = 2
    df = generate_rolling_horizon_metrics(dummy_silver_df, horizon)
    
    # Analyse de l'index 0 (t=0, horizon n=2 -> de t=0 à t=2)
    # Les High de t=0, t=1, t=2 sont : 102.0, 112.0, 115.0. Le max est 115.0
    # Les Low de t=0, t=1, t=2 sont : 98.0, 103.0, 108.0. Le min est 98.0
    # La Close de t+2 est : 108.0
    assert df["f_high_2"].iloc[0] == 115.0
    assert df["f_low_2"].iloc[0] == 98.0
    assert df["f_close_2"].iloc[0] == 108.0
    
    # Calcul des déviations associées (par rapport à open_0 = 100.0)
    assert df["dev_f_high_2"].iloc[0] == pytest.approx(0.15)
    assert df["dev_f_low_2"].iloc[0] == pytest.approx(-0.02)
    assert df["dev_f_close_2"].iloc[0] == pytest.approx(0.08)
    
    # Validation de l'annulation correcte (NaN) près de la bordure terminale
    # A l'index -1 (t=4), l'horizon n=2 projette au-delà de la fin du DataFrame (t=6)
    assert np.isnan(df["f_high_2"].iloc[-1])
    assert np.isnan(df["f_close_2"].iloc[-1])

def test_threshold_barrier_evaluator(dummy_silver_df: pd.DataFrame):
    horizon = 2
    threshold = 2.0  # 2.0%
    df = evaluate_threshold_barriers(dummy_silver_df, horizon, threshold)
    
    col_up = f"barrier_up_h{horizon}_t{threshold}"
    col_down = f"barrier_down_h{horizon}_t{threshold}"
    
    # Index 0 : close_0 = 101.0
    # Seuil haut : 101.0 * 1.02 = 103.02
    # Seuil bas : 101.0 * 0.98 = 98.98
    # Max High de t=0 à t=2 : 115.0 > 103.02 -> True
    # Min Low de t=0 à t=2 : 98.0 < 98.98 -> True
    assert df[col_up].iloc[0]
    assert df[col_down].iloc[0]
    
    # Index 2 : close_2 = 108.0
    # Seuil haut : 108 * 1.02 = 110.16
    # Seuil bas : 108 * 0.98 = 105.84
    # Max High de t=2 à t=4 (indices 2, 3, 4) : max(115.0, 109.0, 104.0) = 115.0 > 110.16 -> True
    # Min Low de t=2 à t=4 (indices 2, 3, 4) : min(108.0, 101.0, 99.0) = 99.0 < 105.84 -> True
    assert df[col_up].iloc[2]
    assert df[col_down].iloc[2]
    
    # Index -1 (t=4) : bordure terminale, pas assez d'éléments pour couvrir l'horizon
    # Doit être forcé à False de manière sécurisée
    assert not df[col_up].iloc[-1]
    assert not df[col_down].iloc[-1]