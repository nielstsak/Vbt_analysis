from pathlib import Path
from typing import List, Dict, Any

class PartitionManager:
    
    def __init__(self, base_path: Path | str):
        self.base_path = Path(base_path)
        self.layers = ["bronze", "silver", "gold"]

    def list_symbols(self) -> List[str]:
        symbols = set()
        if not self.base_path.exists():
            return []
            
        for layer in self.layers:
            layer_path = self.base_path / layer
            if layer_path.exists() and layer_path.is_dir():
                for symbol_dir in layer_path.iterdir():
                    if symbol_dir.is_dir():
                        symbols.add(symbol_dir.name)
                        
        return sorted(list(symbols))

    def get_inventory(self) -> List[Dict[str, Any]]:
        inventory: List[Dict[str, Any]] = []
        if not self.base_path.exists():
            return inventory

        for layer in self.layers:
            layer_path = self.base_path / layer
            if layer_path.exists() and layer_path.is_dir():
                for symbol_dir in layer_path.iterdir():
                    if symbol_dir.is_dir():
                        size, count = self._calculate_directory_stats(symbol_dir)
                        if count > 0:
                            inventory.append({
                                "symbol": symbol_dir.name,
                                "layer": layer,
                                "size_bytes": size,
                                "file_count": count
                            })
                            
        return inventory

    def get_treemap_data(self) -> Dict[str, Dict[str, int]]:
        treemap: Dict[str, Dict[str, int]] = {}
        inventory = self.get_inventory()
        
        for item in inventory:
            symbol = item["symbol"]
            layer = item["layer"]
            size = item["size_bytes"]
            
            if symbol not in treemap:
                treemap[symbol] = {}
                
            treemap[symbol][layer] = size
            
        return treemap

    def _calculate_directory_stats(self, directory: Path) -> tuple[int, int]:
        total_size = 0
        file_count = 0
        
        for file_path in directory.glob("*.parquet"):
            if file_path.is_file():
                total_size += file_path.stat().st_size
                file_count += 1
                
        return total_size, file_count