import re
from typing import Tuple, Optional
from datetime import datetime, timezone

class IngestionTabController:
    """
    Itération technique du contrôleur d'état UI pour le composant d'ingestion.
    Isole la logique de validation et de formatage des vues front-end.
    """
    
    SYMBOL_REGEX = re.compile(r"^[A-Z0-9]{3,20}$")
    
    def __init__(self):
        self._is_locked: bool = False

    def is_locked(self) -> bool:
        return self._is_locked

    def lock_ui(self) -> None:
        self._is_locked = True

    def unlock_ui(self) -> None:
        self._is_locked = False

    def validate_symbol(self, symbol: str) -> Tuple[bool, str]:
        """
        Valide la syntaxe du symbole par expression régulière stricte.
        """
        if not symbol:
            return False, "Le symbole ne peut pas être vide."
            
        if not self.SYMBOL_REGEX.match(symbol):
            return False, "Syntaxe invalide. Utilisez uniquement des lettres majuscules et des chiffres (3 à 20 caractères)."
            
        return True, ""

    def parse_date_range(
        self, 
        start_iso: str, 
        end_iso: Optional[str]
    ) -> Tuple[datetime, datetime]:
        """
        Extrait les objets datetime à partir de chaînes ISO8601.
        Injecte la date système UTC actuelle si la date de fin est omise.
        """
        try:
            start_date = datetime.fromisoformat(start_iso.replace('Z', '+00:00'))
        except ValueError:
            raise ValueError(f"Format de date de début invalide: {start_iso}")

        if end_iso:
            try:
                end_date = datetime.fromisoformat(end_iso.replace('Z', '+00:00'))
            except ValueError:
                raise ValueError(f"Format de date de fin invalide: {end_iso}")
        else:
            end_date = datetime.now(timezone.utc)

        if start_date >= end_date:
            raise ValueError("La date de début doit être strictement antérieure à la date de fin.")

        return start_date, end_date