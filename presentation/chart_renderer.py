import matplotlib
# Configuration du backend matplotlib en mode non-interactif (sans interface graphique locale)
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import seaborn as sns
import pandas as pd
from pathlib import Path

def render_run_visualizations(combined_df: pd.DataFrame, run_dir: Path) -> Path:
    """Génère et sauvegarde des heatmaps de probabilité de franchissement de barrière pour chaque timeframe.

    Args:
        combined_df (pd.DataFrame): Matrice statistique unifiée unie (Gold).
        run_dir (Path): Dossier racine du run actif pour sauvegarder les images.

    Returns:
        Path: Le dossier de sauvegarde des graphiques ('charts/').
    """
    if combined_df.empty:
        raise ValueError("Le DataFrame combiné fourni pour le rendu graphique est vide.")

    charts_dir = run_dir / "charts"
    charts_dir.mkdir(parents=True, exist_ok=True)

    # Récupération des timeframes uniques représentés dans le jeu Gold
    df_reset = combined_df.reset_index()
    timeframes = df_reset["timeframe"].unique()

    for tf in timeframes:
        for direction in ["up", "down"]:
            # Filtrage des métriques de franchissement de barrières de la direction sélectionnée
            metric_label = f"barrier_{direction}"
            tf_mask = (df_reset["timeframe"] == tf) & (df_reset["metric"] == metric_label)
            df_sub = df_reset[tf_mask]

            if df_sub.empty:
                continue

            # Pivotement pour construire la grille 2D (Axe Y: Horizon, Axe X: Seuil)
            pivot_grid = df_sub.pivot(index="horizon", columns="threshold", values="value")

            if pivot_grid.empty:
                continue

            # Tracé du graphique de heatmap
            plt.figure(figsize=(10, 6))
            sns.heatmap(
                pivot_grid,
                annot=True,
                fmt=".4f",
                cmap="RdYlGn" if direction == "up" else "RdYlGn_r",
                vmin=0.0,
                vmax=1.0,
                cbar_kws={"label": "Probabilité Empirique"}
            )

            plt.title(f"Probabilité de franchissement {direction.upper()} - Timeframe {tf.upper()}")
            plt.xlabel("Seuil de variation (%)")
            plt.ylabel("Horizon prospectif (nb bougies)")
            plt.tight_layout()

            # Sauvegarde physique sans affichage de fenêtre locale
            output_file = charts_dir / f"heatmap_{tf}_{direction}.png"
            plt.savefig(output_file, dpi=150)
            plt.close()

    return charts_dir