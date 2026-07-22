import pandas as pd
import vectorbtpro as vbt
from datetime import datetime, timezone

# Désactivation globale des barres de progression tqdm de VectorBT Pro
# pour empêcher les exceptions de threads et de contextes sous l'environnement asynchrone Dash/Flask
vbt.settings.pbar['disable'] = True

def fetch_historical_ohlcv_to_now(symbol: str, base_timeframe: str, start_date: str) -> pd.DataFrame:
    """Télécharge les données de bougies historiques réelles depuis Binance via l'API de VectorBT Pro.

    Args:
        symbol (str): Ticker du marché cible (ex: 'BTCUSDT').
        base_timeframe (str): Intervalle de temps d'origine (ex: '15m').
        start_date (str): Expression de début pour le téléchargement (ex: '3 days ago UTC').

    Returns:
        pd.DataFrame: DataFrame normalisé contenant les colonnes d'OHLCV en minuscules et le symbole.
    """
    cleaned_symbol = symbol.strip().upper()
    cleaned_tf = base_timeframe.strip()
    
    # Requête de téléchargement via le moteur VectorBT Pro
    data = vbt.BinanceData.pull(cleaned_symbol, start=start_date, timeframe=cleaned_tf)
    df = data.get()
    
    if df.empty:
        raise ValueError(f"Aucune donnée retournée par Binance pour {cleaned_symbol} ({cleaned_tf}).")
        
    # Normalisation des colonnes MultiIndex ou SingleIndex retournées par VectorBT Pro
    if isinstance(df.columns, pd.MultiIndex):
        new_cols = []
        for col in df.columns:
            found = False
            for val in col:
                val_str = str(val).lower()
                if val_str in {"open", "high", "low", "close", "volume"}:
                    new_cols.append(val_str)
                    found = True
                    break
            if not found:
                new_cols.append(str(col[0]).lower())
        df.columns = new_cols
    else:
        df.columns = [str(col).lower() for col in df.columns]
        
    # Validation et localisation temporelle stricte en UTC
    if df.index.tz is None:
        df = df.tz_localize("UTC")
    else:
        df = df.tz_convert("UTC")
        
    df.index.name = "timestamp"
    
    # Tri par ordre chronologique pour assurer la cohérence
    df = df.sort_index()
    
    # Injection du symbole pour la sandbox de filtrage
    df["symbol"] = cleaned_symbol
    
    return df