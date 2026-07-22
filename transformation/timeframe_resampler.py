import re
import pandas as pd
from datetime import datetime, timezone

def parse_timeframe_to_pandas_freq(timeframe_str: str) -> str:
    """Analyse et convertit les formats de timeframe personnalisés (ex: 1h30m, 6h) en chaînes de fréquence Pandas.

    Args:
        timeframe_str (str): Identifiant de l'intervalle temporel (ex: '1h30m', '4h').

    Returns:
        str: Format de fréquence compatible Pandas (ex: '90min', '240min').
    """
    cleaned_tf = timeframe_str.strip().lower()
    pattern = r"^(?:(\d+)h)?(?:(\d+)m(?:in)?)?$"
    match = re.match(pattern, cleaned_tf)
    
    if not match:
        raise ValueError(f"Le format de l'intervalle temporel est invalide : '{timeframe_str}'")
        
    hours, minutes = match.groups()
    total_minutes = 0
    if hours:
        total_minutes += int(hours) * 60
    if minutes:
        total_minutes += int(minutes)
        
    if total_minutes <= 0:
        raise ValueError(f"L'intervalle temporel doit correspondre à une durée positive non nulle : {timeframe_str}")
        
    return f"{total_minutes}min"

def resample_ohlcv_to_target(bronze_df: pd.DataFrame, target_timeframe: str) -> pd.DataFrame:
    """Rééchantillonne les bougies 15m de la couche Bronze vers l'intervalle supérieur sans lookahead bias.

    Args:
        bronze_df (pd.DataFrame): Données d'origine 15 minutes validées de la couche Bronze.
        target_timeframe (str): Intervalle cible (ex: '30m', '1h', '4h', '6h').

    Returns:
        pd.DataFrame: Jeu de données rééchantillonné.
    """
    if bronze_df.empty:
        raise ValueError("Le DataFrame d'entrée Bronze est vide.")
        
    required_cols = {"open", "high", "low", "close", "volume"}
    if not required_cols.issubset(bronze_df.columns):
        raise ValueError(f"Le DataFrame d'entrée doit contenir les colonnes OHLCV standard : {required_cols}")
        
    freq_str = parse_timeframe_to_pandas_freq(target_timeframe)
    
    # Agrégation déterministe
    agg_rules = {
        "open": "first",
        "high": "max",
        "low": "min",
        "close": "last",
        "volume": "sum"
    }
    
    # Conserver les colonnes additionnelles si présentes (ex: symbol)
    if "symbol" in bronze_df.columns:
        agg_rules["symbol"] = "first"
        
    resampled_df = bronze_df.resample(freq_str, closed="left", label="left").agg(agg_rules)
    resampled_df = resampled_df.dropna(subset=["open", "high", "low", "close"])
    
    # Élimination systématique du biais de lookahead sur la dernière bougie en cours de formation
    if not resampled_df.empty:
        now_utc = datetime.now(timezone.utc)
        last_index = resampled_df.index[-1]
        
        # Calcul de la durée de l'intervalle rééchantillonné en minutes
        minutes_delta = int(freq_str.replace("min", ""))
        expected_end_of_last_candle = last_index + pd.Timedelta(minutes=minutes_delta)
        
        # Si la bougie n'est pas complètement fermée à l'instant t, elle est retirée
        if expected_end_of_last_candle > now_utc:
            resampled_df = resampled_df.iloc[:-1]
            
    return resampled_df

def verify_resampled_volume_sum(original_df: pd.DataFrame, resampled_df: pd.DataFrame) -> bool:
    """Valide l'intégrité de la transformation en comparant la somme globale des volumes échangés.

    Args:
        original_df (pd.DataFrame): DataFrame source (ex: Bronze).
        resampled_df (pd.DataFrame): DataFrame rééchantillonné résultant (ex: Silver).

    Returns:
        bool: True si la conservation du volume est assurée (à l'exclusion des bougies non clôturées retirées).
    """
    if "volume" not in original_df.columns or "volume" not in resampled_df.columns:
        return False
        
    if resampled_df.empty:
        return original_df.empty
        
    # Calcul des volumes sur la plage temporelle effectivement conservée dans le DataFrame rééchantillonné
    start_time = resampled_df.index[0]
    # La dernière bougie conservée se termine à : index + intervalle
    # On récupère le décalage à partir de la différence d'index si possible ou de l'intervalle théorique
    if len(resampled_df) > 1:
        timeframe_delta = resampled_df.index[1] - resampled_df.index[0]
    else:
        # Cas limite à un seul élément
        timeframe_delta = original_df.index[-1] - original_df.index[0] # Approximation
        
    end_time = resampled_df.index[-1] + timeframe_delta
    
    # Filtrer le DataFrame d'origine pour ne couvrir que la plage finale conservée
    matching_original = original_df[(original_df.index >= start_time) & (original_df.index < end_time)]
    
    sum_original = matching_original["volume"].sum()
    sum_resampled = resampled_df["volume"].sum()
    
    # Validation avec tolérance aux erreurs d'arrondi sur les flottants
    return abs(sum_original - sum_resampled) < 1e-4