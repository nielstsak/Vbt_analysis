import sys
from pathlib import Path

# Résolution de la racine de l'espace de travail vbt_analysis
root_dir = Path(__file__).resolve().parents[1]
if str(root_dir) not in sys.path:
    sys.path.insert(0, str(root_dir))

# Résolution alternative si les dossiers de code sont imbriqués sous crypto_analytics_engine
engine_dir = root_dir / "crypto_analytics_engine"
if engine_dir.exists() and str(engine_dir) not in sys.path:
    sys.path.insert(0, str(engine_dir))