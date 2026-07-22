import os
import json
from pathlib import Path
from typing import Dict, Any, List, Tuple
from datetime import datetime, timezone

from presentation.ui.interfaces import AbstractPipelineService
from data_management.storage_gateway import create_local_run_directory, write_parquet_atomic
from data_management.partition_manager import resolve_run_partition_path
from ingestion.binance_client_connector import fetch_historical_ohlcv_to_now
from ingestion.raw_data_validator import validate_ingested_data
from transformation.timeframe_resampler import resample_ohlcv_to_target, verify_resampled_volume_sum
from transformation.symbol_isolation_enforcer import enforce_symbol_sandbox
from feature_engineering.intraday_deviation_calculator import calculate_intraday_candle_deviations
from feature_engineering.rolling_extremum_engine import generate_rolling_horizon_metrics
from feature_engineering.threshold_barrier_evaluator import evaluate_threshold_barriers
from analytics.statistical_aggregator import compile_empirical_probabilities
from analytics.matrix_combiner import combine_multidimensional_matrices
from presentation.chart_renderer import render_run_visualizations
from presentation.tabular_reporter import generate_markdown_summary_report

class RunManagerService(AbstractPipelineService):
    """Implémentation SOLID conforme du service de gestion des exécutions du pipeline.

    Encapsule la coordination des tâches I/O et d'analyse quantitative en dehors de l'UI.
    """

    def __init__(self, workspace_root: Path):
        self._workspace_root: Path = workspace_root
        self._runs_dir: Path = workspace_root / "runs"
        self._runs_dir.mkdir(parents=True, exist_ok=True)

    def run_ingestion_and_resampling(self, symbol: str, start_date: str, upscale_timeframes: List[str]) -> Tuple[str, Dict[str, Any]]:
        cleaned_symbol = symbol.strip().upper()
        cleaned_tfs = [tf.strip().lower() for tf in upscale_timeframes if tf.strip()]
        
        # Création d'un répertoire de run unifié
        timestamp_str = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
        run_id = f"run_{timestamp_str}_ingest_{cleaned_symbol}"
        run_dir = create_local_run_directory(self._workspace_root, run_id)
        
        try:
            with enforce_symbol_sandbox(cleaned_symbol):
                # Phase 1 : Acquisition de données réelles
                raw_df = fetch_historical_ohlcv_to_now(cleaned_symbol, "15m", start_date)
                cleaned_raw, report = validate_ingested_data(raw_df)
                
                # Sauvegarde physique Bronze
                bronze_path = resolve_run_partition_path(run_dir, cleaned_symbol, "15m", "raw")
                write_parquet_atomic(cleaned_raw, bronze_path / "bronze_ohlcv.parquet")
                
                # Phase 2 : Rééchantillonnage de bougies Silver
                for tf in cleaned_tfs:
                    resampled_df = resample_ohlcv_to_target(cleaned_raw, tf)
                    if not verify_resampled_volume_sum(cleaned_raw, resampled_df):
                        raise RuntimeError(f"Conservation du volume rejetée lors de l'analyse du timeframe {tf}")
                        
                    silver_path = resolve_run_partition_path(run_dir, cleaned_symbol, tf, "resampled")
                    write_parquet_atomic(resampled_df, silver_path / "silver_ohlcv.parquet")

            # Persistance du manifest descriptif de run
            manifest = {
                "run_id": run_id,
                "status": "INGESTED",
                "symbol": cleaned_symbol,
                "timeframes": cleaned_tfs,
                "start_date": start_date,
                "updated_at": datetime.now(timezone.utc).isoformat()
            }
            with open(run_dir / "run_manifest.json", "w", encoding="utf-8") as f:
                json.dump(manifest, f, indent=4)
                
            report_dict = {
                "total_candles": report.total_candles,
                "missing_intervals": report.missing_intervals,
                "price_inversions": report.price_inversions,
                "repaired_records": report.repaired_records
            }
            return f"Succès : Ingestion Bronze et Resampling Silver finalisés pour {cleaned_symbol} (ID: {run_id}).", report_dict
            
        except Exception as e:
            return f"Échec d'ingestion : {str(e)}", {}

    def _find_latest_run_for_symbol(self, symbol: str) -> Path:
        """Parcourt dynamiquement les dossiers de run pour localiser le dernier contenant l'actif recherché."""
        target_symbol = symbol.strip().upper()
        if not self._runs_dir.exists():
            raise FileNotFoundError("Le dossier global de runs n'existe pas encore.")
            
        for path in sorted(self._runs_dir.iterdir(), key=os.path.getmtime, reverse=True):
            if path.is_dir() and (path / "run_manifest.json").exists():
                try:
                    with open(path / "run_manifest.json", "r", encoding="utf-8") as f:
                        manifest = json.load(f)
                    if manifest.get("symbol", "").upper() == target_symbol:
                        return path
                except Exception:
                    continue
        raise FileNotFoundError(f"Aucune base de données d'ingestion valide trouvée pour le symbole {target_symbol}.")

    def run_base_analysis(self, symbol: str, timeframes_to_analyze: List[str], analysis_horizon: int) -> Tuple[str, Path]:
        cleaned_symbol = symbol.strip().upper()
        cleaned_tfs = [tf.strip().lower() for tf in timeframes_to_analyze if tf.strip()]
        
        try:
            run_dir = self._find_latest_run_for_symbol(cleaned_symbol)
            aggregates = {}
            
            with enforce_symbol_sandbox(cleaned_symbol):
                for tf in cleaned_tfs:
                    silver_file = resolve_run_partition_path(run_dir, cleaned_symbol, tf, "resampled") / "silver_ohlcv.parquet"
                    if not silver_file.exists():
                        continue
                        
                    silver_df = pd.read_parquet(silver_file)
                    dev_df = calculate_intraday_candle_deviations(silver_df)
                    metrics_df = generate_rolling_horizon_metrics(dev_df, analysis_horizon)
                    
                    # Persistance des features calculées
                    analysis_path = resolve_run_partition_path(run_dir, cleaned_symbol, tf, "base_analysis")
                    write_parquet_atomic(metrics_df, analysis_path / "base_ohlcv.parquet")
                    
                    # Compilation statistique
                    stat_df = compile_empirical_probabilities(metrics_df)
                    aggregates[tf] = stat_df
                    
            if not aggregates:
                raise FileNotFoundError("Aucune donnée Silver n'est disponible pour les timeframes sélectionnés.")
                
            # Combinaison et fusion de la couche Gold intermédiaire
            combined_df = combine_multidimensional_matrices(aggregates, run_dir)
            
            # Mise à jour du manifest
            with open(run_dir / "run_manifest.json", "r", encoding="utf-8") as f:
                manifest = json.load(f)
            manifest["status"] = "BASE_ANALYZED"
            manifest["base_horizon"] = analysis_horizon
            manifest["updated_at"] = datetime.now(timezone.utc).isoformat()
            with open(run_dir / "run_manifest.json", "w", encoding="utf-8") as f:
                json.dump(manifest, f, indent=4)
                
            return f"Succès : Calculs d'écarts intraday et d'extrema d'horizons futurs finalisés (horizon={analysis_horizon}).", run_dir
        except Exception as e:
            return f"Échec de l'analyse de base : {str(e)}", Path(".")

    def run_threshold_analysis(self, symbol: str, timeframes_to_analyze: List[str], analysis_horizon: int, threshold_pct: float) -> Tuple[str, Path]:
        cleaned_symbol = symbol.strip().upper()
        cleaned_tfs = [tf.strip().lower() for tf in timeframes_to_analyze if tf.strip()]
        
        try:
            run_dir = self._find_latest_run_for_symbol(cleaned_symbol)
            aggregates = {}
            
            with enforce_symbol_sandbox(cleaned_symbol):
                for tf in cleaned_tfs:
                    silver_file = resolve_run_partition_path(run_dir, cleaned_symbol, tf, "resampled") / "silver_ohlcv.parquet"
                    if not silver_file.exists():
                        continue
                        
                    silver_df = pd.read_parquet(silver_file)
                    barrier_df = evaluate_threshold_barriers(silver_df, analysis_horizon, threshold_pct)
                    
                    # Persistance des barrières calculées
                    threshold_path = resolve_run_partition_path(run_dir, cleaned_symbol, tf, "threshold_analysis")
                    write_parquet_atomic(barrier_df, threshold_path / "threshold_ohlcv.parquet")
                    
                    # Compilation statistique
                    stat_df = compile_empirical_probabilities(barrier_df)
                    aggregates[tf] = stat_df
                    
            if not aggregates:
                raise FileNotFoundError("Données temporelles Silver absentes.")
                
            # Agrégation, fusion, génération des rapports et tracés graphiques
            combined_df = combine_multidimensional_matrices(aggregates, run_dir)
            render_run_visualizations(combined_df, run_dir)
            generate_markdown_summary_report(combined_df, run_dir)
            
            # Mise à jour finale du statut dans le manifest
            with open(run_dir / "run_manifest.json", "r", encoding="utf-8") as f:
                manifest = json.load(f)
            manifest["status"] = "COMPLETED"
            manifest["thresh_horizon"] = analysis_horizon
            manifest["threshold_pct"] = threshold_pct
            manifest["updated_at"] = datetime.now(timezone.utc).isoformat()
            with open(run_dir / "run_manifest.json", "w", encoding="utf-8") as f:
                json.dump(manifest, f, indent=4)
                
            return f"Succès : Franchissements de seuils ({threshold_pct}%) calculés. Graphiques et rapports actualisés.", run_dir
        except Exception as e:
            return f"Échec de l'analyse des seuils : {str(e)}", Path(".")

    def get_run_history_options(self) -> List[Dict[str, str]]:
        options = []
        if self._runs_dir.exists():
            for folder in sorted(self._runs_dir.iterdir(), key=os.path.getmtime, reverse=True):
                if folder.is_dir() and (folder / "run_manifest.json").exists():
                    try:
                        with open(folder / "run_manifest.json", "r", encoding="utf-8") as f:
                            manifest = json.load(f)
                        label = f"{folder.name} ({manifest.get('symbol')} - {manifest.get('status')})"
                        options.append({"label": label, "value": str(folder)})
                    except Exception:
                        options.append({"label": folder.name, "value": str(folder)})
        return options