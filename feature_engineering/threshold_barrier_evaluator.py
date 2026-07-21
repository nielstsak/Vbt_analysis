import pandas as pd

def evaluate_threshold_barriers(silver_df: pd.DataFrame, analysis_horizon: int, threshold_pct: float) -> pd.DataFrame:
    """Evaluates if future price extremes cross percentage-based threshold barriers relative to the closing price.

    Purpose & Logic:
        Calculates if the highest high or lowest low over the horizon crosses 
        a threshold relative to the current Close price:
        - `up_cross_h_p = Max(High[t...t+horizon]) > Close(t) * (1.0 + threshold_pct / 100.0)` -> True/False
        - `down_cross_h_p = Min(Low[t...t+horizon]) < Close(t) * (1.0 - threshold_pct / 100.0)` -> True/False

    Args:
        silver_df (pd.DataFrame): Resampled candlestick data.
        analysis_horizon (int): Future horizon window.
        threshold_pct (float): Percentage threshold parameter.

    Returns:
        pd.DataFrame: Original dataframe with added boolean crossing flags.

    Guardrails & Boundary Checks:
        - Sets outputs to `NaN` or `False` near the end of the dataset where the 
          remaining data is shorter than the horizon.
        - Rounds calculated prices to 8 decimal places to prevent floating-point precision issues.

    Failure Modes & Mitigations:
        - Empty Horizons: Raises an explicit ValueError if the horizon is less than or equal to zero.
    """
    ...