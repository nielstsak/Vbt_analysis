# Crypto Analytics Engine (CAE)

Crypto Analytics Engine est un environnement d'ingestion de données de marché, de traitement multi-timeframe et d'analyse quantitative déterministe. Il permet d'évaluer les probabilités empiriques de franchissement de barrières de prix et d'analyser les déviations de prix passées et futures par rapport à l'ouverture, en éliminant les biais de lookahead et en garantissant la reproductibilité des calculs.

L'application s'appuie sur la bibliothèque VectorBT Pro pour l'acquisition de données réelles depuis Binance et propose une double interface : un outil en ligne de commande (CLI) et un tableau de bord web interactif (Dash).

---

## 1. Architecture Logicielle et Fichiers du Projet

Le projet respecte les principes SOLID, le couplage faible et applique l'architecture Lakehouse (Bronze, Silver, Gold).

```text
vbt_analysis/
│
├── pytest.ini                            # Configuration globale de pytest et filtrage des alertes
├── requirements.txt                      # Dépendances système et lien vers la version locale de vbt.pro
├── main.py                               # Script d'exécution en ligne de commande (CLI)
├── app.py                                # Application Web interactive (Dash Dashboard)
│
├── data_management/
│   ├── __init__.py                       # Marqueur de package python
│   ├── storage_gateway.py                # Gestion des écritures atomiques (.tmp puis swap) et lectures Parquet
│   └── partition_manager.py              # Résolution des chemins physiques et scanneur de runs pour le Dashboard
│
├── ingestion/
│   ├── binance_client_connector.py       # Téléchargement via vbt.BinanceData et normalisation de l'index
│   └── raw_data_validator.py             # Validation de continuité, réparation d'inversions et nettoyage de prix
│
├── transformation/
│   ├── __init__.py                       # Marqueur de package python
│   ├── timeframe_resampler.py            # Rééchantillonnage temporel 15m -> MTF sans biais de lookahead
│   └── symbol_isolation_enforcer.py      # Isolation des calculs par Thread-Local pour éviter les fuites multi-symboles
│
├── feature_engineering/
│   ├── intraday_deviation_calculator.py  # Calcul des déviations intraday (dev_high, dev_low, dev_close) vs Open(t)
│   ├── rolling_extremum_engine.py        # Calcul vectorisé d'extrema d'horizons futurs (de t à t+n) vs Open(t)
│   └── threshold_barrier_evaluator.py    # Évaluation de barrières booléennes (True/False) par rapport à Close(t)
│
├── analytics/
│   ├── statistical_aggregator.py         # Calcul des probabilités empiriques et critères de significativité
│   └── matrix_combiner.py                # Fusion multi-timeframe de la couche Gold persistée sur disque
│
├── presentation/
│   ├── chart_renderer.py                 # Rendu de heatmaps de probabilités au format PNG (Headless mode)
│   └── tabular_reporter.py               # Génération de rapports analytiques haute densité au format Markdown
│
└── tests/
    ├── conftest.py                       # Configuration des chemins d'importation sys.path dynamiques
    ├── test_data_management.py           # Tests unitaires du stockage et du gestionnaire de partitions
    ├── test_transformation.py            # Tests de rééchantillonnage, conservation de volume et d'isolation
    ├── test_orchestrator.py              # Tests du validateur de données brutes, du parser CLI et du pipeline
    ├── test_features.py                  # Tests des calculs de déviations et d'évaluation des barrières
    └── test_analytics.py                 # Tests d'agrégation, de fusion, de rendu de heatmaps et de rapports
2. Configuration de l'Environnement
L'exécution nécessite l'utilisation d'un environnement virtuel configuré sous le nom de package (vbt_analysis_venv).
Prerequis : Installation de VectorBT Pro
Le projet dépend de la version commerciale de vectorbt.pro spécifiée localement sur votre machine :
Chemin physique de l'archive : C:\Users\niels\OneDrive\Documents\Pro_vbt\src\pipeline_optimization\vectorbt.pro-2026.4.7.zip
Étape d'initialisation :
Activez votre environnement virtuel local.
Installez l'intégralité des dépendances système via le fichier de consignes requirements.txt :


pip install -r requirements.txt
3. Guide d'Utilisation
A. Utilisation en Ligne de Commande (Terminal CLI)
Le script main.py permet d'exécuter l'intégralité des étapes du pipeline de données (Téléchargement -> Validation -> Stockage Bronze -> Rééchantillonnage Silver -> Analyse Gold -> Rendu des Graphiques & Rapports) directement depuis votre console.
Options disponibles :
--symbol :  de l'actif financier (par défaut: BTCUSDT).
--start-date : Date d'origine pour l'historique de téléchargement (par défaut: 3 days ago UTC).
--upscale-timeframes : Liste de timeframes d'analyses séparés par des virgules (par défaut: 30m,1h,4h).
--horizon : Horizon prospectif d'analyse en nombre de bougies (par défaut: 12).
--threshold : Seuil en pourcentage de variation pour l'évaluation des barrières (par défaut: 1.5).
--workspace : Dossier racine utilisé pour l'espace de travail (par défaut: ./workspace).
Exemple de commande d'exécution réelle :


python main.py --symbol BTCUSDT --start-date "5 days ago UTC" --upscale-timeframes "30m,1h,2h" --horizon 12 --threshold 1.5
L'avancement s'affiche de manière interactive dans votre terminal. Le pipeline crée un répertoire de run unique (ex : ./workspace/runs/run_20260721_180000_a8b9c1d2/) contenant le manifest, les tables Parquet de chaque couche, les heatmaps PNG et le rapport Markdown d'analyse.
B. Utilisation de l'Interface Graphique (Web UI / Dashboard)
L'application app.py lance un tableau de bord interactif complet et local codé avec la bibliothèque Dash et stylisé avec Dash Bootstrap Components (thème sombre DARKLY).
Lancement de l'interface :
Exécutez le script d'application pour démarrer le serveur de développement :


python app.py
Ouvrez ensuite votre navigateur internet et accédez à l'adresse suivante : http://127.0.0.1:8050
Fonctionnalités de l'interface :
Paramétrage à la carte : Personnalisez les variables d'analyse (Asset, Date de début, Timeframes cibles, Horizons et Seuils) directement via des formulaires d'écriture.
Exécution dynamique : Cliquez sur le bouton de lancement pour démarrer le traitement. Les logs d'étapes (hooks d'exécution) s'affichent en temps réel dans la console intégrée au bas de l'écran.
Chargement de l'Historique : Un sélecteur dynamique liste l'intégralité des analyses passées stockées localement. Sélectionnez un run existant pour charger instantanément ses données.
Onglet Rapport de Synthèse : Affiche directement le rapport haute densité structuré au format Markdown.
Onglet Visualisations : Affiche dynamiquement les grilles thermiques (heatmaps) calculées pour chaque timeframe.
Onglet Matrice de Données Gold : Permet d'explorer de manière interactive l'intégralité des probabilités et déviations combinées issues de la table Parquet Gold unifiée du run choisi.
4. Exécution de la Suite de Tests
La suite de tests unitaires et d'intégration couvre l'intégralité des 15 fichiers de calcul et d'orchestration. Les tests combinent des jeux de données d'assertion simulés et un test de téléchargement/transformation réel connectant directement l'API VectorBT Pro à l'échange Binance.
Pour lancer l'exécution ordonnée des 20 tests d'assertion du projet :


pytest tests/test_data_management.py tests/test_transformation.py tests/test_orchestrator.py tests/test_features.py tests/test_analytics.py