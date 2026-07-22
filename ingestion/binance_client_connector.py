import requests
import time
from typing import List, Dict, Any
from urllib.parse import urljoin

class BinanceClientConnector:
    """
    Itération technique : Client REST pour l'acquisition de klines.
    
    Limitations factuelles:
    - Exécution IO bloquante synchrone (requests).
    - Délai statique (sleep) pour le rate-limiting, sans exploitation dynamique des headers d'utilisation de l'API.
    """
    
    def __init__(self, base_url: str = "https://api.binance.com"):
        self.base_url = base_url
        self.endpoint = "/api/v3/klines"

    def get_historical_klines(self, symbol: str, start_ts: int, end_ts: int, interval: str = "15m") -> List[Dict[str, Any]]:
        """
        Args:
            symbol (str): Identifiant de l'actif.
            start_ts (int): Timestamp de début en millisecondes.
            end_ts (int): Timestamp de fin en millisecondes.
            interval (str): Granularité temporelle de la bougie.
            
        Returns:
            List[Dict[str, Any]]: Matrice de dictionnaires standardisés.
        """
        all_klines = []
        current_start = start_ts
        limit = 1000

        while current_start < end_ts:
            params = {
                "symbol": symbol,
                "interval": interval,
                "startTime": current_start,
                "endTime": end_ts,
                "limit": limit
            }
            
            response = requests.get(urljoin(self.base_url, self.endpoint), params=params, timeout=10)
            
            if response.status_code != 200:
                raise ConnectionError(f"HTTP {response.status_code}: {response.text}")

            data = response.json()
            if not data:
                break

            for row in data:
                all_klines.append({
                    "timestamp": int(row[0]),
                    "open": float(row[1]),
                    "high": float(row[2]),
                    "low": float(row[3]),
                    "close": float(row[4]),
                    "volume": float(row[5])
                })

            last_timestamp = int(data[-1][0])
            if current_start == last_timestamp + 1:
                break
                
            current_start = last_timestamp + 1
            time.sleep(0.2)

        return all_klines