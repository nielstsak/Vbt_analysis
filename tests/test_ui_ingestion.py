import pytest
from datetime import datetime, timezone
from presentation.ui.components.ingestion_tab import IngestionTabController

def test_controller_validates_correct_symbol():
    controller = IngestionTabController()
    is_valid, _ = controller.validate_symbol("BTCUSDT")
    assert is_valid is True

def test_controller_rejects_invalid_symbol():
    controller = IngestionTabController()
    is_valid, error = controller.validate_symbol("btc-usdt!*")
    assert is_valid is False
    assert "invalide" in error.lower()
    
    is_valid, error = controller.validate_symbol("BT")
    assert is_valid is False

def test_controller_evaluates_default_end_date():
    controller = IngestionTabController()
    
    start_date = "2023-01-01T00:00:00Z"
    parsed_start, parsed_end = controller.parse_date_range(start_date, None)
    
    assert parsed_start.year == 2023
    assert parsed_start.tzinfo == timezone.utc
    
    now = datetime.now(timezone.utc)
    # Vérification que la date de fin générée est très proche de 'now'
    assert (now - parsed_end).total_seconds() < 2.0

def test_controller_parses_provided_end_date():
    controller = IngestionTabController()
    
    start_date = "2023-01-01T00:00:00Z"
    end_date = "2023-12-31T23:59:59Z"
    parsed_start, parsed_end = controller.parse_date_range(start_date, end_date)
    
    assert parsed_end.year == 2023
    assert parsed_end.month == 12
    assert parsed_end.day == 31

def test_controller_locking_mechanism():
    controller = IngestionTabController()
    assert controller.is_locked() is False
    
    controller.lock_ui()
    assert controller.is_locked() is True
    
    controller.unlock_ui()
    assert controller.is_locked() is False