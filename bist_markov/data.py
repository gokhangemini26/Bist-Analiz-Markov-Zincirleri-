"""BIST / VIOP veri katmani — TradingView WebSocket.

Not: VIOP vadeli kontratlari (XU030D) TradingView anonim WebSocket API'sinde
erisim kisitlidir; XU030 dayanak endeks proxy kullanilir (yon analizi icin
eksiksiz; baz fark ~0-5 puan olup ihmal edilebilir duzeyedir).
"""

from __future__ import annotations

import pandas as pd

# ticker_key: (tv_symbol, exchange, label)
SYMBOL_MAP: dict[str, tuple[str, str, str]] = {
    # Ana endeksler
    "BIST100": ("XU100", "BIST", "BIST 100 Endeksi"),
    "BIST30":  ("XU030", "BIST", "BIST 30 Endeksi"),
    # VIOP vadeli kontratlar — dayanak endeks proxy
    "XU030D":  ("XU030", "BIST", "BIST 30 Futures — Yakın Vade (XU030 proxy)"),
    "XU030D2": ("XU030", "BIST", "BIST 30 Futures — Sonraki Vade (XU030 proxy)"),
    # Eski uyumluluk
    "XU030F":  ("XU030", "BIST", "BIST 30 Futures"),
    "XU100F":  ("XU100", "BIST", "BIST 100"),
    "XU100":   ("XU100", "BIST", "BIST 100 Endeksi"),
    "XU030":   ("XU030", "BIST", "BIST 30 Endeksi"),
}


def resolve_symbol(ticker: str) -> tuple[str, str, str]:
    """Returns (tv_symbol, exchange, label)."""
    t = ticker.upper().strip()
    if t in SYMBOL_MAP:
        return SYMBOL_MAP[t]
    return t, "BIST", t


def fetch_ohlcv(ticker: str, years: int = 5, interval: str = "1d") -> pd.DataFrame:
    from .tv_client import get_hist

    tv_symbol, exchange, label = resolve_symbol(ticker)
    n_bars = years * 260

    df = get_hist(symbol=tv_symbol, exchange=exchange, n_bars=n_bars, interval=interval)

    df.attrs["symbol"]    = f"{exchange}:{tv_symbol}"
    df.attrs["label"]     = label
    df.attrs["requested"] = ticker.upper().strip()
    return df
