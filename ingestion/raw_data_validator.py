import pandas as pd
from typing import Tuple, List
from dataclasses import dataclass
from datetime import datetime, timezone

@dataclass(frozen=True)
class IngestionValidationReport:
    is_valid: bool
    total_candles: int
    missing_intervals: int
    zero_price_count: int
    price_inversions: int
    repaired_records: int

def validate_ingested_data(raw_df: pd.DataFrame, expected_interval_min: int = 15) -> Tuple[pd.DataFrame, IngestionValidationReport]:
    """Valide la structure et la qualité des données OHLCV importées de la couche Bronze.

    Args:
        raw_df (pd.DataFrame): DataFrame brut importé.
        expected_interval_min (int): Pas d'échantillonnage temporel attendu en minutes.

    Returns:
        Tuple[pd.DataFrame, IngestionValidationReport]: Le DataFrame nettoyé/réparé et son rapport d'audit de qualité.
    """
    if raw_df.empty:
        raise ValueError("Impossible de valider un DataFrame vide.")
        
    required_cols = {"open", "high", "low", "close", "volume"}
    if not required_cols.issubset(raw_df.columns):
        raise ValueError(f"Le schéma de données brut est invalide. Colonnes requises : {required_cols}")

    # Tri chronologique systématique
    cleaned_df = raw_df.sort_index().copy()

    # Localisation en UTC
    if cleaned_df.index.tz is None:
        cleaned_df = cleaned_df.tz_localize("UTC")
    else:
        cleaned_df = cleaned_df.tz_convert("UTC")

    # Élimination systématique de la dernière bougie en cours (non clôturée)
    now_utc = datetime.now(timezone.utc)
    last_timestamp = cleaned_df.index[-1]
    expected_end_of_last = last_timestamp + pd.Timedelta(minutes=expected_interval_min)
    
    if expected_end_of_last > now_utc:
        cleaned_df = cleaned_df.iloc[:-1]

    if cleaned_df.empty:
        raise ValueError("Toutes les bougies ont été écartées car non clôturées ou hors limites.")

    # Détection des inversions de prix (ex: High < Low)
    inverted_mask = cleaned_df["high"] < cleaned_df["low"]
    price_inversions_count = int(inverted_mask.sum())
    repaired_records = 0
    
    if price_inversions_count > 0:
        # Réparation par permutation des valeurs High et Low inversées
        high_vals = cleaned_df.loc[inverted_mask, "high"].copy()
        cleaned_df.loc[inverted_mask, "high"] = cleaned_df.loc[inverted_mask, "low"]
        cleaned_df.loc[inverted_mask, "low"] = high_vals
        repaired_records += price_inversions_count

    # Détection des valeurs de prix impossibles (inférieures ou égales à zéro)
    invalid_prices_mask = (
        (cleaned_df["open"] <= 0) | 
        (cleaned_df["high"] <= 0) | 
        (cleaned_df["low"] <= 0) | 
        (cleaned_df["close"] <= 0)
    )
    zero_price_count = int(invalid_prices_mask.sum())
    
    if zero_price_count > 0:
        cleaned_df = cleaned_df[~invalid_prices_mask].copy()

    # Détection des trous de données (gaps temporels)
    expected_range = pd.date_range(
        start=cleaned_df.index[0],
        end=cleaned_df.index[-1],
        freq=f"{expected_interval_min}min",
        tz="UTC"
    )
    missing_intervals = len(expected_range) - len(cleaned_df.index.unique())

    # Détermination de l'état de validité globale
    is_valid = (zero_price_count == 0) and (price_inversions_count == 0) and (missing_intervals == 0)

    report = IngestionValidationReport(
        is_valid=is_valid,
        total_candles=len(cleaned_df),
        missing_intervals=max(0, missing_intervals),
        zero_price_count=zero_price_count,
        price_inversions=price_inversions_count,
        repaired_records=repaired_records
    )

    return cleaned_df, report