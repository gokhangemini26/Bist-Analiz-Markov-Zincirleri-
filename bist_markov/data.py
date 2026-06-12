"""BIST / VIOP veri katmani (yfinance).

VIOP vadeli kontratlari Yahoo Finance'te yok; yakin vade kontratlar icin
dayanak endeks proxy olarak kullanilir (yon analizi icin yeterli):
  XU030F -> XU030.IS, XU100F -> XU100.IS, USDTRYF -> USDTRY=X
"""

from __future__ import annotations

import time

import pandas as pd

VIOP_PROXY = {
    "XU030F": "XU030.IS",
    "XU030D1!": "XU030.IS",
    "XU100F": "XU100.IS",
    "USDTRYF": "USDTRY=X",
}


def resolve_symbol(ticker: str) -> str:
    t = ticker.upper().strip()
    if t in VIOP_PROXY:
        return VIOP_PROXY[t]
    if t.endswith(".IS") or "=" in t or t.startswith("^"):
        return t
    return f"{t}.IS"


def fetch_ohlcv(ticker: str, years: int = 5, interval: str = "1d") -> pd.DataFrame:
    import yfinance as yf

    symbol = resolve_symbol(ticker)
    end = pd.Timestamp.now("UTC").normalize()
    start = end - pd.DateOffset(years=years)

    for attempt in (1, 2):
        try:
            df = yf.download(
                symbol,
                start=start.strftime("%Y-%m-%d"),
                end=end.strftime("%Y-%m-%d"),
                interval=interval,
                progress=False,
                auto_adjust=True,
            )
        except Exception as exc:
            print(f"  ! yfinance hata (deneme {attempt}): {exc}")
            df = pd.DataFrame()
        if df is not None and not df.empty:
            break
        if attempt == 1:
            time.sleep(20)
    else:
        df = pd.DataFrame()

    if df is None or df.empty:
        raise RuntimeError(f"{symbol} icin veri alinamadi (Yahoo rate-limit olabilir).")

    if isinstance(df.columns, pd.MultiIndex):
        df.columns = df.columns.get_level_values(0)
    df = df[["Open", "High", "Low", "Close", "Volume"]].dropna()
    df.attrs["symbol"] = symbol
    df.attrs["requested"] = ticker.upper().strip()
    return df
