import pytest
from unittest.mock import patch, Mock
from ingestion.binance_client_connector import BinanceClientConnector

@pytest.fixture
def mock_binance_response():
    return [
        [1672531200000, "16.0", "16.5", "15.9", "16.2", "100.5", 1672532099999, "1625.0", 10, "50.0", "810.0", "0"],
        [1672532100000, "16.2", "16.8", "16.1", "16.7", "200.0", 1672532999999, "3300.0", 20, "100.0", "1650.0", "0"]
    ]

@patch("requests.get")
def test_get_historical_klines_success(mock_get, mock_binance_response):
    mock_response = Mock()
    mock_response.status_code = 200
    mock_response.json.return_value = mock_binance_response
    mock_get.return_value = mock_response

    connector = BinanceClientConnector()
    klines = connector.get_historical_klines("BTCUSDT", 1672531200000, 1672532999999)

    assert len(klines) == 2
    assert klines[0]["timestamp"] == 1672531200000
    assert klines[0]["close"] == 16.2
    assert klines[1]["volume"] == 200.0
    assert mock_get.call_count == 1

@patch("requests.get")
def test_get_historical_klines_pagination(mock_get):
    mock_page_1 = Mock()
    mock_page_1.status_code = 200
    mock_page_1.json.return_value = [[1000, "1.0", "2.0", "0.5", "1.5", "10"]]

    mock_page_2 = Mock()
    mock_page_2.status_code = 200
    mock_page_2.json.return_value = [[2000, "1.5", "2.5", "1.0", "2.0", "20"]]

    mock_empty = Mock()
    mock_empty.status_code = 200
    mock_empty.json.return_value = []

    mock_get.side_effect = [mock_page_1, mock_page_2, mock_empty]

    connector = BinanceClientConnector()
    klines = connector.get_historical_klines("BTCUSDT", 1000, 3000)

    assert len(klines) == 2
    assert mock_get.call_count == 3
    
@patch("requests.get")
def test_get_historical_klines_http_error(mock_get):
    mock_response = Mock()
    mock_response.status_code = 429
    mock_response.text = "Too Many Requests"
    mock_get.return_value = mock_response

    connector = BinanceClientConnector()
    with pytest.raises(ConnectionError) as excinfo:
        connector.get_historical_klines("BTCUSDT", 1000, 2000)
        
    assert "HTTP 429" in str(excinfo.value)