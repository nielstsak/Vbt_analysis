import pandas as pd
from typing import Dict, Any

class ChartRenderer:
    
    def __init__(self):
        self._base_layout = {
            "paper_bgcolor": "#222831",
            "plot_bgcolor": "#393E46",
            "font": {"color": "#DFD0B8"},
            "xaxis": {
                "gridcolor": "#948979",
                "zerolinecolor": "#948979"
            },
            "yaxis": {
                "gridcolor": "#948979",
                "zerolinecolor": "#948979"
            },
            "margin": {"l": 40, "r": 40, "t": 40, "b": 40}
        }

    def create_ohlc_figure(self, df: pd.DataFrame, symbol: str) -> Dict[str, Any]:
        x_data = [] if df.empty else df.index.astype(str).tolist()
        
        trace = {
            "type": "candlestick",
            "x": x_data,
            "open": [] if df.empty else df['Open'].tolist(),
            "high": [] if df.empty else df['High'].tolist(),
            "low": [] if df.empty else df['Low'].tolist(),
            "close": [] if df.empty else df['Close'].tolist(),
            "name": symbol
        }
        
        layout = self._base_layout.copy()
        layout["title"] = f"{symbol} - OHLC (15m)"
        layout["xaxis"]["rangeslider"] = {"visible": False}
        
        return {
            "data": [trace],
            "layout": layout
        }

    def create_volume_figure(self, df: pd.DataFrame, symbol: str) -> Dict[str, Any]:
        x_data = [] if df.empty else df.index.astype(str).tolist()
        
        trace = {
            "type": "bar",
            "x": x_data,
            "y": [] if df.empty else df['Volume'].tolist(),
            "name": "Volume",
            "marker": {"color": "#DFD0B8"}
        }
        
        layout = self._base_layout.copy()
        layout["title"] = f"{symbol} - Distribution des Volumes"
        
        return {
            "data": [trace],
            "layout": layout
        }