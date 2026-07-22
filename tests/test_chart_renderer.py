import pytest
import pandas as pd
from datetime import datetime, timezone, timedelta
from presentation.chart_renderer import ChartRenderer

@pytest.fixture
def sample_ohlcv_data() -> pd.DataFrame:
    base_time = datetime(2023, 1, 1, 0, 0, tzinfo=timezone.utc)
    times = [base_time + timedelta(minutes=15 * i) for i in range(3)]
    return pd.DataFrame({
        'Open': [100.0, 101.0, 102.0],
        'High': [102.0, 103.0, 103.5],
        'Low': [99.0, 100.0, 101.0],
        'Close': [101.0, 102.0, 101.5],
        'Volume': [1000, 1100, 1200]
    }, index=pd.DatetimeIndex(times, name='timestamp'))

def test_chart_renderer_ohlc_structure(sample_ohlcv_data: pd.DataFrame):
    renderer = ChartRenderer()
    figure = renderer.create_ohlc_figure(sample_ohlcv_data, "BTCUSDT")
    
    assert "data" in figure
    assert "layout" in figure
    
    trace = figure["data"][0]
    assert trace["type"] == "candlestick"
    assert trace["name"] == "BTCUSDT"
    
    assert len(trace["x"]) == 3
    assert len(trace["open"]) == 3
    
    layout = figure["layout"]
    assert layout["paper_bgcolor"] == "#222831"
    assert layout["plot_bgcolor"] == "#393E46"
    assert layout["font"]["color"] == "#DFD0B8"

def test_chart_renderer_volume_structure(sample_ohlcv_data: pd.DataFrame):
    renderer = ChartRenderer()
    figure = renderer.create_volume_figure(sample_ohlcv_data, "BTCUSDT")
    
    trace = figure["data"][0]
    assert trace["type"] == "bar"
    assert trace["name"] == "Volume"
    
    assert list(trace["y"]) == [1000, 1100, 1200]
    assert figure["layout"]["xaxis"]["gridcolor"] == "#948979"

def test_chart_renderer_empty_data():
    renderer = ChartRenderer()
    empty_df = pd.DataFrame()
    
    ohlc = renderer.create_ohlc_figure(empty_df, "ETHUSDT")
    vol = renderer.create_volume_figure(empty_df, "ETHUSDT")
    
    assert len(ohlc["data"][0]["x"]) == 0
    assert len(vol["data"][0]["x"]) == 0