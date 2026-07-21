from dataclasses import dataclass, field
from pathlib import Path
from typing import List, Callable, Dict, Any, Optional

@dataclass(frozen=True)
class DataPipelineParams:
    symbol: str
    base_timeframe: str  # e.g., "15m"
    upscale_timeframes: List[str]  # e.g., ["30m", "1h", "4h", "6h"]
    start_date: str  # ISO 8601 string: "YYYY-MM-DD"
    # end_date is programmatically locked to "now UTC"

@dataclass(frozen=True)
class BaseAnalysisParams:
    symbol: str
    timeframes_to_analyze: List[str]  # Must be a subset of saved timeframes
    analysis_horizon: int  # Max value of n for lookahead intervals

@dataclass(frozen=True)
class ThresholdAnalysisParams:
    symbol: str
    timeframes_to_analyze: List[str]
    analysis_horizon: int
    threshold_pct: float  # e.g., 1.5 for 1.5%

@dataclass(frozen=True)
class GlobalExecutionConfig:
    run_id: str  # Generated unique run identifier (e.g., "run_20260329_142205_a8b9")
    workspace_root: Path  # Root directory for storage
    pipeline: DataPipelineParams
    base_analysis: Optional[BaseAnalysisParams] = None
    threshold_analysis: Optional[ThresholdAnalysisParams] = None
    

def bind_ui_payload_to_config(payload: Dict[str, Any]) -> GlobalExecutionConfig:
    """Parses and validates interactive configurations received from the user interface.

    Purpose & Logic:
        Accepts dynamic variables from UI inputs and binds them into a strongly typed,
        immutable GlobalExecutionConfig object. It automatically assigns a unique, timestamped 
        run ID and locks the pipeline's end_date parameters to current UTC coordinates.

    Args:
        payload (Dict[str, Any]): Dynamic dictionary containing raw UI parameters.

    Returns:
        GlobalExecutionConfig: Validated and structured runtime specifications.

    Guardrails & Boundary Checks:
        - Confirms that base_timeframe is exactly "15m".
        - Checks that all target upscale_timeframes represent multiples of 15 minutes.
        - Verifies that thresholds are strictly positive values (threshold_pct > 0.0).
        - Enforces that start_date represents a valid, non-future calendar day.

    Failure Modes & Mitigations:
        - Parameter Mismatch Exception: Raises an explicit AssertionError if any validation 
          checks fail, returning the error to the UI to update user input states.
    """
    ...

def register_execution_hook(event_name: str, callback: Callable[[Dict[str, Any]], None]) -> None:
    """Registers reactive callback functions to trigger when specific pipeline execution milestones are reached.

    Purpose & Logic:
        Enables decoupling of execution flows from UI telemetry. Registered callbacks are
        placed into a centralized, thread-safe dispatcher map, allowing external monitors to 
        respond when processing phases complete.

    Args:
        event_name (str): Identifier of the target milestone (e.g., "ON_STAGE_COMPLETE", "ON_RUN_SUCCESS").
        callback (Callable[[Dict[str, Any]], None]): Executable function containing event handling logic.

    Returns:
        None

    Guardrails & Boundary Checks:
        - Restricts target event names to a predefined set of supported orchestrator events.

    Failure Modes & Mitigations:
        - Duplicate Handlers: Overwrites existing callback mappings silently, preventing memory 
          leaks from redundant connection attempts.
    """
    ...