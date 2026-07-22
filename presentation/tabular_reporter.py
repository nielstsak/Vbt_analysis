import pandas as pd
from pathlib import Path

def generate_markdown_summary_report(combined_df: pd.DataFrame, run_dir: Path) -> Path:
    """Génère un rapport textuel haute densité structuré en Markdown basé sur la matrice unifiée.

    Args:
        combined_df (pd.DataFrame): La matrice statistique globale fusionnée (Gold).
        run_dir (Path): Dossier cible du run actif pour enregistrer le rapport.

    Returns:
        Path: Le chemin complet du rapport Markdown généré sur le disque.
    """
    if combined_df.empty:
        raise ValueError("Le DataFrame combiné fourni pour le rapport textuel est vide.")

    charts_dir = run_dir / "charts"
    charts_dir.mkdir(parents=True, exist_ok=True)
    report_file = charts_dir / "summary_report.md"

    # Conversion de l'index pour faciliter l'écriture des itérations de lignes
    df_reset = combined_df.reset_index()

    markdown_lines = []
    markdown_lines.append(f"# RAPPORT SYNTHÉTIQUE DES EXTRÊMES ET BARRIÈRES")
    markdown_lines.append(f"* Généré le : {pd.Timestamp.now().strftime('%Y-%m-%d %H:%M:%S')}")
    markdown_lines.append(f"* Run ID associé : `{run_dir.name}`")
    markdown_lines.append("\n---\n")

    # 1. Section des probabilités de barrières franchies
    markdown_lines.append("## 1. Probabilités de franchissement de barrières de seuils")
    markdown_lines.append("| Timeframe | Direction | Horizon (bougies) | Seuil (%) | Échantillon | Probabilité | Stat. Signifiant |")
    markdown_lines.append("| :---:     | :---:     | :---:             | :---:     | :---:       | :---:       | :---:            |")

    barrier_rows = df_reset[df_reset["metric"].str.startswith("barrier_")]
    for _, row in barrier_rows.iterrows():
        direction = "HAUSSIER" if "up" in row["metric"] else "BAISSIER"
        significance = "OUI" if row["is_significant"] else "*NON (échantillon faible)*"
        
        markdown_lines.append(
            f"| {str(row['timeframe']).upper()} "
            f"| {direction} "
            f"| {int(row['horizon'])} "
            f"| {float(row['threshold'])}% "
            f"| {int(row['sample_count'])} "
            f"| {float(row['value']):.4f} "
            f"| {significance} |"
        )

    markdown_lines.append("\n---\n")

    # 2. Section des moyennes d'écarts et volatilités attendues
    markdown_lines.append("## 2. Moyennes d'écarts intraday et prospects par rapport à l'ouverture")
    markdown_lines.append("| Timeframe | Indicateur | Horizon (bougies) | Échantillon | Écart moyen (%) |")
    markdown_lines.append("| :---:     | :---:      | :---:             | :---:       | :---:           |")

    dev_rows = df_reset[~df_reset["metric"].str.startswith("barrier_")]
    for _, row in dev_rows.iterrows():
        indicator_name = str(row["metric"]).upper()
        # Conversion de la déviation brute en pourcentage d'écart moyen
        deviation_pct = float(row["value"]) * 100.0
        
        markdown_lines.append(
            f"| {str(row['timeframe']).upper()} "
            f"| {indicator_name} "
            f"| {int(row['horizon'])} "
            f"| {int(row['sample_count'])} "
            f"| {deviation_pct:+.4f}% |"
        )

    # Écriture finale sécurisée
    with open(report_file, "w", encoding="utf-8") as f:
        f.write("\n".join(markdown_lines))

    return report_file