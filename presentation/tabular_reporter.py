import pandas as pd
from pathlib import Path

def generate_markdown_summary_report(run_dir: Path, timeframe: str) -> str:
    """Formats run-specific statistical tables into markdown reports.

    Purpose & Logic:
        Reads statistical data from the run folder and converts it into a markdown table, 
        making it easy to read and display on the dashboard.

    Args:
        run_dir (Path): Active run directory.
        timeframe (str): Timeframe to summarize.

    Returns:
        str: Markdown-formatted report string.

    Guardrails & Boundary Checks:
        - Formats probabilities to 4 decimal places for clarity and consistency.
        - Highlights statistically insignificant values in the output.

    Failure Modes & Mitigations:
        - File Access Error: Returns an error message string instead of failing 
          if files are temporarily inaccessible.
    """
    ...