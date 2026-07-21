import pandas as pd
from pathlib import Path
from typing import List

def combine_run_metrics_across_timeframes(run_dir: Path, timeframes: List[str]) -> pd.DataFrame:
    """Combines statistical results from different timeframes into a single run-specific table.

    Purpose & Logic:
        Reads separate timeframe result files within a run directory and combines them 
        into a single multi-index table, making it easier for the dashboard to retrieve run results.

    Args:
        run_dir (Path): Active run folder path.
        timeframes (List[str]): Timeframes to combine.

    Returns:
        pd.DataFrame: Combined multi-index statistical table.

    Guardrails & Boundary Checks:
        - Confirms all expected timeframe files exist in the run folder before combining.
        - Ensures consistent data types across combined columns.

    Failure Modes & Mitigations:
        - Missing Files: Logs a warning and skips missing files to prevent execution failures 
          if some timeframe files are missing.
    """
    ...