from pathlib import Path

def render_run_visualizations(run_dir: Path, timeframe: str) -> Path:
    """Generates and saves visual charts for the specified run and timeframe.

    Purpose & Logic:
        Reads consolidated statistical data from the run directory and generates:
        1. Heatmaps showing crossing probabilities across various horizons and thresholds.
        2. Distribution curves showing typical price deviations.
        Saves output charts directly to the run's `charts/` folder.

    Args:
        run_dir (Path): Base run folder path.
        timeframe (str): Timeframe to visualize.

    Returns:
        Path: Path to the directory where generated charts are saved.

    Guardrails & Boundary Checks:
        - Closes active image objects immediately after saving to prevent memory leak issues.
        - Limits chart dimensions to standard sizes.

    Failure Modes & Mitigations:
        - Headless Environments: Uses headless rendering backends (e.g., `matplotlib.use('Agg')`) 
          to allow execution in non-GUI CLI and web environments.
    """
    ...