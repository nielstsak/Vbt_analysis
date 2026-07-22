import threading
from contextlib import contextmanager
from typing import Generator
import pandas as pd

# Utilisation d'un conteneur Thread-Local pour isoler les contextes d'exécution par symbole
_thread_local_storage = threading.local()

@contextmanager
def enforce_symbol_sandbox(symbol: str) -> Generator[None, None, None]:
    """Établit un contexte sécurisé limitant l'exécution au symbole actif.

    Args:
        symbol (str): Le symbole unique autorisé dans ce thread d'exécution.

    Yields:
        None: Transmet le contrôle au bloc d'exécution interne.
    """
    if not symbol or not isinstance(symbol, str):
        raise ValueError("Un symbole d'isolation textuel non vide doit être spécifié.")
        
    cleaned_symbol = symbol.strip().upper()
    
    # Enregistrement du symbole de contrôle dans le stockage local du thread
    previous_symbol = getattr(_thread_local_storage, "active_symbol", None)
    _thread_local_storage.active_symbol = cleaned_symbol
    
    try:
        yield
    finally:
        # Restauration ou nettoyage de l'état précédent à la fermeture du contexte
        if previous_symbol is None:
            if hasattr(_thread_local_storage, "active_symbol"):
                delattr(_thread_local_storage, "active_symbol")
        else:
            _thread_local_storage.active_symbol = previous_symbol

def verify_isolation_integrity(df: pd.DataFrame, expected_symbol: str) -> bool:
    """Vérifie qu'un DataFrame ne contient aucune donnée étrangère au symbole attendu.

    Args:
        df (pd.DataFrame): Le DataFrame à auditer.
        expected_symbol (str): Le symbole unique toléré.

    Returns:
        bool: True si l'intégrité de l'isolation est validée.
    """
    # Si le DataFrame possède une colonne explicite pour identifier les symboles
    target_symbol = expected_symbol.strip().upper()
    
    if "symbol" in df.columns:
        unique_symbols = df["symbol"].unique()
        if len(unique_symbols) > 1 or (len(unique_symbols) == 1 and unique_symbols[0] != target_symbol):
            return False
            
    # Vérification par rapport au stockage de thread-local actif
    context_symbol = getattr(_thread_local_storage, "active_symbol", None)
    if context_symbol and context_symbol != target_symbol:
        return False
        
    return True

def strip_foreign_symbol_records(df: pd.DataFrame, expected_symbol: str) -> pd.DataFrame:
    """Filtre de manière stricte et renvoie un DataFrame nettoyé de tout symbole tiers.

    Args:
        df (pd.DataFrame): Le DataFrame brut entrant.
        expected_symbol (str): Le seul symbole dont les données doivent être conservées.

    Returns:
        pd.DataFrame: DataFrame filtré.
    """
    target_symbol = expected_symbol.strip().upper()
    
    # Sécurité interne : validation par rapport au thread-local actif si présent
    context_symbol = getattr(_thread_local_storage, "active_symbol", None)
    if context_symbol and context_symbol != target_symbol:
        raise RuntimeError(
            f"Violation de la sandbox d'isolation ! Symbole attendu par le contexte: {context_symbol}, "
            f"filtrage demandé pour: {target_symbol}"
        )
        
    if "symbol" in df.columns:
        filtered_df = df[df["symbol"] == target_symbol].copy()
        return filtered_df
        
    return df.copy()