import threading
import pandas as pd
import pytest
from datetime import datetime, timezone, timedelta
from ingestion.binance_client_connector import fetch_historical_ohlcv_to_now
from transformation.symbol_isolation_enforcer import (
    enforce_symbol_sandbox,
    verify_isolation_integrity,
    strip_foreign_symbol_records
)
from transformation.timeframe_resampler import (
    parse_timeframe_to_pandas_freq,
    resample_ohlcv_to_target,
    verify_resampled_volume_sum
)

def test_parse_timeframe_to_pandas_freq():
    assert parse_timeframe_to_pandas_freq("30m") == "30min"
    assert parse_timeframe_to_pandas_freq("1h30m") == "90min"
    assert parse_timeframe_to_pandas_freq("4h") == "240min"
    assert parse_timeframe_to_pandas_freq("6h") == "360min"
    
    with pytest.raises(ValueError, match="Le format de l'intervalle temporel est invalide"):
        parse_timeframe_to_pandas_freq("invalid")
        
    with pytest.raises(ValueError, match="L'intervalle temporel doit correspondre à une durée positive"):
        parse_timeframe_to_pandas_freq("0m")

def test_real_data_download_and_transformation():
    """Télécharge exactement ~100 klines réels de Binance et valide leur transformation (TDD réel)."""
    # 1. Téléchargement de données réelles sur les dernières 48 heures (suffisant pour avoir 100+ klines de 15m)
    symbol = "BTCUSDT"
    df_real = fetch_historical_ohlcv_to_now(symbol=symbol, base_timeframe="15m", start_date="2 days ago UTC")
    
    # Validation du volume téléchargé
    assert len(df_real) >= 100, f"Le téléchargement réel n'a récupéré que {len(df_real)} bougies, attendu >= 100."
    
    # 2. Slicing strict pour isoler exactement les 100 derniers klines d'analyse
    df_100_klines = df_real.iloc[-100:].copy()
    assert len(df_100_klines) == 100
    
    # Validation structurelle des colonnes réelles normalisées
    assert list(df_100_klines.columns[:5]) == ["open", "high", "low", "close", "volume"]
    assert (df_100_klines["symbol"] == "BTCUSDT").all()
    
    # 3. Rééchantillonnage vers un intervalle d'une heure (1h)
    resampled_1h = resample_ohlcv_to_target(df_100_klines, "1h")
    
    # Assertion de présence de données résiduelles après rééchantillonnage
    assert len(resampled_1h) > 0, "Le rééchantillonnage a vidé le jeu de données réel."
    
    # 4. Vérification stricte de l'intégrité de la conservation des volumes réels
    # (Le resampler gère dynamiquement la coupe de la bougie courante pour éviter le lookahead bias)
    volume_conserved = verify_resampled_volume_sum(df_100_klines, resampled_1h)
    assert volume_conserved, "La somme des volumes avant/après rééchantillonnage sur données réelles a dérivé."

def test_resample_ohlcv_to_target_lookahead_bias_prevention():
    # Génération d'une bougie virtuelle démarrant à l'instant présent UTC (donc non finalisée)
    now_utc = datetime.now(timezone.utc)
    
    dates = pd.date_range(start=now_utc, periods=1, freq="15min", tz="UTC")
    data = {"open": [100.0], "high": [101.0], "low": [99.0], "close": [100.0], "volume": [100.0]}
    df = pd.DataFrame(data, index=dates)
    
    # Rééchantillonnage vers un horizon cible de 30m
    resampled = resample_ohlcv_to_target(df, "30m")
    
    # La bougie doit être rejetée car elle n'est pas encore finalisée (lookahead prevention)
    assert len(resampled) == 0

def test_symbol_isolation_enforcer_context():
    with enforce_symbol_sandbox("BTCUSDT"):
        assert verify_isolation_integrity(pd.DataFrame(), "BTCUSDT") is True
        assert verify_isolation_integrity(pd.DataFrame(), "ETHUSDT") is False

def test_symbol_isolation_enforcer_multithread():
    errors = []
    
    def thread_target():
        try:
            with enforce_symbol_sandbox("SOLUSDT"):
                assert verify_isolation_integrity(pd.DataFrame(), "SOLUSDT") is True
                assert verify_isolation_integrity(pd.DataFrame(), "BTCUSDT") is False
        except AssertionError as e:
            errors.append(str(e))

    thread = threading.Thread(target=thread_target)
    
    with enforce_symbol_sandbox("BTCUSDT"):
        thread.start()
        thread.join()
        
        assert verify_isolation_integrity(pd.DataFrame(), "BTCUSDT") is True
        
    assert len(errors) == 0, f"Erreurs détectées dans le thread secondaire: {errors}"

def test_strip_foreign_symbol_records():
    # Création d'un petit DataFrame d'exemple multi-symboles
    now = datetime.now(timezone.utc)
    dates = pd.date_range(start=now, periods=2, freq="15min", tz="UTC")
    data = {
        "open": [100.0, 200.0],
        "high": [101.0, 201.0],
        "low": [99.0, 199.0],
        "close": [100.0, 200.0],
        "volume": [100.0, 200.0],
        "symbol": ["BTCUSDT", "ETHUSDT"]
    }
    df = pd.DataFrame(data, index=dates)
    
    with enforce_symbol_sandbox("BTCUSDT"):
        cleaned_df = strip_foreign_symbol_records(df, "BTCUSDT")
        
        # L'enregistrement étranger (ETHUSDT) doit être éliminé de l'analyse sandboxée
        assert len(cleaned_df) == 1
        assert (cleaned_df["symbol"] == "BTCUSDT").all()

def test_strip_foreign_symbol_records_context_violation_raises_error():
    now = datetime.now(timezone.utc)
    dates = pd.date_range(start=now, periods=1, freq="15min", tz="UTC")
    data = {"open": [100.0], "high": [101.0], "low": [99.0], "close": [100.0], "volume": [100.0], "symbol": ["BTCUSDT"]}
    df = pd.DataFrame(data, index=dates)
    
    with enforce_symbol_sandbox("ETHUSDT"):
        with pytest.raises(RuntimeError, match="Violation de la sandbox d'isolation"):
            strip_foreign_symbol_records(df, "BTCUSDT")