from typing import Optional, Callable

class SymbolIsolationEnforcer:
    
    def __init__(self, purge_callback: Optional[Callable[[], None]] = None):
        self._current_symbol: Optional[str] = None
        self._purge_callback = purge_callback

    def lock_symbol(self, symbol: str) -> None:
        if self._current_symbol != symbol:
            self._current_symbol = symbol
            self._trigger_purge()

    def get_current_symbol(self) -> Optional[str]:
        return self._current_symbol

    def validate_context(self, symbol: str) -> None:
        if self._current_symbol != symbol:
            raise ValueError(f"Context violation. Locked: {self._current_symbol}, Requested: {symbol}")

    def manual_purge(self) -> None:
        self._trigger_purge()

    def _trigger_purge(self) -> None:
        if self._purge_callback:
            self._purge_callback()