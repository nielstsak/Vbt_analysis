import argparse
import sys
from pathlib import Path
from orchestrator.cli_controller import bind_ui_payload_to_config, register_execution_hook
from orchestrator.pipeline_executor import run_custom_analysis_flow
from analytics.matrix_combiner import combine_multidimensional_matrices
from presentation.chart_renderer import render_run_visualizations
from presentation.tabular_reporter import generate_markdown_summary_report

def print_terminal_progress(stage: str, message: str) -> None:
    """Affiche une barre de progression simplifiée et colorée dans le terminal."""
    sys.stdout.write(f"\r\033[94m[{stage.upper():<25}]\033[0m {message:<60}")
    sys.stdout.flush()

def setup_cli_hooks() -> None:
    """Enregistre les hooks réactifs pour afficher la progression en temps réel sur le terminal."""
    register_execution_hook("on_pipeline_started", lambda p: print_terminal_progress("Initialisation", f"Création du run {p['run_id']}"))
    register_execution_hook("on_ingestion_started", lambda p: print_terminal_progress("Ingestion", "Téléchargement des klines réels depuis Binance..."))
    register_execution_hook("on_ingestion_complete", lambda p: print_terminal_progress("Ingestion OK", f"Import de {p['total_records']} bougies finalisé"))
    register_execution_hook("on_transformation_started", lambda p: print_terminal_progress("Transformation", "Rééchantillonnage multi-timeframe..."))
    register_execution_hook("on_transformation_complete", lambda p: print_terminal_progress("Transformation OK", f"Timeframes générés : {p['upscaled_timeframes']}"))
    register_execution_hook("on_pipeline_completed", lambda p: sys.stdout.write(f"\n\033[92m[SUCCÈS]\033[0m Pipeline terminé. Résultats exportés dans {p['run_dir']}\n"))
    register_execution_hook("on_pipeline_failed", lambda p: sys.stdout.write(f"\n\033[91m[ÉCHEC]\033[0m Erreur lors de l'exécution : {p['error']}\n"))

def main() -> None:
    """Point d'entrée CLI pour exécuter le pipeline de téléchargement et d'analyse directement depuis le terminal."""
    parser = argparse.ArgumentParser(description="Crypto Analytics Engine - Lancement CLI de téléchargement et d'analyse")
    
    parser.add_name = parser.add_argument
    parser.add_name("--symbol", type=str, default="BTCUSDT", help="Symbole de marché à analyser (ex: BTCUSDT)")
    parser.add_name("--start-date", type=str, default="3 days ago UTC", help="Expression de début pour l'historique")
    parser.add_name("--upscale-timeframes", type=str, default="30m,1h,4h", help="Timeframes d'analyse séparés par des virgules")
    parser.add_name("--horizon", type=int, default=12, help="Horizon prospectif d'analyse (en nombre de bougies)")
    parser.add_name("--threshold", type=float, default=1.5, help="Seuil de franchissement de barrière en %")
    parser.add_name("--workspace", type=str, default="./workspace", help="Dossier racine pour l'espace de travail")

    args = parser.parse_args()
    
    # 1. Préparation du payload de configuration
    timeframes_list = [tf.strip() for tf in args.upscale_timeframes.split(",") if tf.strip()]
    
    payload = {
        "workspace_root": args.workspace,
        "pipeline": {
            "symbol": args.symbol,
            "base_timeframe": "15m",
            "upscale_timeframes": timeframes_list,
            "start_date": args.start_date
        },
        "base_analysis": {
            "analysis_horizon": args.horizon,
            "timeframes_to_analyze": timeframes_list
        },
        "threshold_analysis": {
            "analysis_horizon": args.horizon,
            "threshold_pct": args.threshold,
            "timeframes_to_analyze": timeframes_list
        }
    }
    
    # 2. Liaison des hooks et exécution
    setup_cli_hooks()
    
    try:
        config = bind_ui_payload_to_config(payload)
        run_dir = run_custom_analysis_flow(config)
        
        # 3. Traitements de fin de run pour les rapports et visualisations
        gold_file = run_dir / "data" / "gold_combined_metrics.parquet"
        if gold_file.exists():
            combined_df = pd = pd.read_parquet(gold_file)
            render_run_visualizations(combined_df, run_dir)
            generate_markdown_summary_report(combined_df, run_dir)
            sys.stdout.write(f"\033[92m[VISUALISATIONS OK]\033[0m Heatmaps et rapports Markdown générés dans {run_dir / 'charts'}\n")
            
    except Exception as err:
        sys.stderr.write(f"\033[91m[ERREUR GLOBALE]\033[0m {str(err)}\n")
        sys.exit(1)

if __name__ == "__main__":
    import pandas as pd # Import requis pour la lecture Parquet post-run
    main()