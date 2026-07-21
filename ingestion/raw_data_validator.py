from dataclasses import dataclass
import pandas as pd
from typing import Tuple

@dataclass(frozen=True)
class IngestionValidationReport:
    is_valid: bool
    total_candles: int
    missing_intervals: int
    zero_price_count: int
    price_inversions: int

def validate_ingested_data(raw_df: pd.DataFrame, expected_interval_min: int = 15) -> IngestionValidationReport:
    """Validates the structure and data quality of newly downloaded market data.

    Purpose & Logic:
        Runs quality checks on the downloaded dataset. It verifies the column schema,
        checks for missing intervals, searches for invalid zero or negative prices,
        and flags price inversions (where High < Low or Low > Close).

    Args:
        raw_df (pd.DataFrame): Incoming raw market data.
        expected_interval_min (int): Expected step size in minutes between candles.

    Returns:
        IngestionValidationReport: Summary of data validation results.

    Guardrails & Boundary Checks:
        - Requires the dataframe index to be a valid, localized UTC DatetimeIndex.
        - Requires all pricing parameters to be positive, non-zero values.

    Failure Modes & Mitigations:
        - Incomplete Candles: Discards the last index row if it is still open 
          at the current execution time, preventing incomplete data from being processed.
    """
    ...