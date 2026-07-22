import pytest
from pathlib import Path
from data_management.partition_manager import PartitionManager

def test_partition_manager_lists_symbols(tmp_path: Path):
    bronze_dir = tmp_path / "bronze"
    (bronze_dir / "BTCUSDT").mkdir(parents=True)
    (bronze_dir / "ETHUSDT").mkdir(parents=True)
    
    manager = PartitionManager(tmp_path)
    symbols = manager.list_symbols()
    
    assert set(symbols) == {"BTCUSDT", "ETHUSDT"}

def test_partition_manager_inventory_and_size(tmp_path: Path):
    btc_bronze = tmp_path / "bronze" / "BTCUSDT"
    btc_bronze.mkdir(parents=True)
    
    file1 = btc_bronze / "data1.parquet"
    file1.write_bytes(b"0123456789")
    
    file2 = btc_bronze / "data2.parquet"
    file2.write_bytes(b"01234")
    
    manager = PartitionManager(tmp_path)
    inventory = manager.get_inventory()
    
    assert len(inventory) == 1
    assert inventory[0]["symbol"] == "BTCUSDT"
    assert inventory[0]["layer"] == "bronze"
    assert inventory[0]["size_bytes"] == 15
    assert inventory[0]["file_count"] == 2

def test_partition_manager_treemap_data(tmp_path: Path):
    btc_bronze = tmp_path / "bronze" / "BTCUSDT"
    btc_bronze.mkdir(parents=True)
    (btc_bronze / "file.parquet").write_bytes(b"123")
    
    btc_silver = tmp_path / "silver" / "BTCUSDT"
    btc_silver.mkdir(parents=True)
    (btc_silver / "file.parquet").write_bytes(b"12345")
    
    manager = PartitionManager(tmp_path)
    treemap = manager.get_treemap_data()
    
    assert "BTCUSDT" in treemap
    assert treemap["BTCUSDT"]["bronze"] == 3
    assert treemap["BTCUSDT"]["silver"] == 5

def test_partition_manager_handles_empty_root(tmp_path: Path):
    manager = PartitionManager(tmp_path)
    
    assert manager.list_symbols() == []
    assert manager.get_inventory() == []
    assert manager.get_treemap_data() == {}