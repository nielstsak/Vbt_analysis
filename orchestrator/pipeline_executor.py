import pandas as pd
from typing import Callable, Optional
from ingestion.raw_data_validator import RawDataValidator
from data_management.storage_gateway import BronzeStorageGateway

class IngestionPipeline:

    def __init__(self, validator: RawDataValidator, storage: BronzeStorageGateway):
        self._validator = validator
        self._storage = storage
        self._is_running = False

    def is_running(self) -> bool:
        return self._is_running

    def execute(
        self, 
        symbol: str, 
        raw_data: pd.DataFrame, 
        log_callback: Callable[[str], None]
    ) -> Optional[str]:
        if self._is_running:
            log_callback("ERROR: Pipeline already running. Execution rejected.")
            return None

        self._is_running = True
        log_callback(f"INFO: Démarrage de l'acquisition pour le symbole {symbol}.")

        try:
            is_valid, validation_logs = self._validator.validate(raw_data)
            
            for log_msg in validation_logs:
                log_callback(log_msg)

            if not is_valid:
                log_callback("ERROR: Échec de la validation structurelle. Arrêt du pipeline.")
                return None

            saved_path = self._storage.save_raw_data(symbol, raw_data)
            log_callback(f"INFO: Enregistrement réussi dans la couche Bronze : {saved_path.name}")
            
            return str(saved_path)

        except Exception as e:
            log_callback(f"FATAL: Erreur inattendue lors de l'exécution : {str(e)}")
            return None
            
        finally:
            self._is_running = False
            log_callback("INFO: Libération du verrouillage d'état de l'orchestrateur.")