import pandas as pd

def calculate_intraday_candle_deviations(silver_df: pd.DataFrame) -> pd.DataFrame:
    """Calculates relative price deviations within each candle interval.

    Purpose & Logic:
        Calculates intraday variations relative to the Open price at index $t$ 
        to analyze typical price movements during the interval:
        - `dev_high = (high_t / open_t) - 1.0`
        - `dev_low = (low_t / open_t) - 1.0`
        - `dev_close = (close_t / open_t) - 1.0`

    Args:
        silver_df (pd.DataFrame): Standardized candle data.

    Returns:
        pd.DataFrame: Original dataframe containing added deviation columns.

    Guardrails & Boundary Checks:
        - Verifies that Open prices are positive to prevent division-by-zero errors.
        - Confirms output values align with logical rules (e.g., `dev_high >= 0.0` and `dev_low <= 0.0`).

    Failure Modes & Mitigations:
        - Missing Price Elements: Interpolates missing values or drops invalid rows 
          to ensure calculation consistency.
    """
    ...