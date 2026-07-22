import os
import pandas as pd
from pathlib import Path
from datetime import datetime, timezone
import pyarrow as pa
import pyarrow.parquet as pq

class BronzeStorageGateway:
    """
    Itération technique gérant la persistance déterministe et isolée des données brutes.
    """
    
    def __init__(self, base_path: Path | str):
        self.base_path = Path(base_path) / "bronze"
        self.base_path.mkdir(parents=True, exist_ok=True)

    def save_raw_data(self, symbol: str, df: pd.DataFrame) -> Path:
        """
        Enregistre le dataset validé dans un répertoire isolé par symbole.
        Garantit l'atomicité de l'écriture via renommage POSIX.
        
        Args:
            symbol (str): Identifiant du marché cible.
            df (pd.DataFrame): Données temporelles validées.
            
        Returns:
            Path: Chemin absolu du fichier Parquet généré.
        """
        symbol_dir = self.base_path / symbol.upper()
        symbol_dir.mkdir(parents=True, exist_ok=True)
        
        timestamp_str = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
        final_filename = f"{symbol.upper()}_15m_{timestamp_str}.parquet"
        temp_filename = f"{final_filename}.tmp"
        
        final_path = symbol_dir / final_filename
        temp_path = symbol_dir / temp_filename
        
        table = pa.Table.from_pandas(df)
        
        try:
            pq.write_table(table, temp_path, compression='snappy')
            os.replace(temp_path, final_path)
        except Exception as e:
            if temp_path.exists():
                temp_path.unlink()
            raise IOError(f"Échec de l'écriture atomique pour {symbol}: {str(e)}")
            
        return final_path