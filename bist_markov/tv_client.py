"""TradingView WebSocket OHLCV istemcisi.

TradingView'un halka acik veri akisi protokolu uzerinden OHLCV barlari ceker.
Kimlik dogrulama gerektirmez (anonim token kullanilir).
"""

from __future__ import annotations

import json
import random
import re
import string
import time

import pandas as pd
import websocket

_TV_WS = "wss://data.tradingview.com/socket.io/websocket"

_INTERVAL_MAP = {
    "1d":  "1D",
    "1wk": "1W",
    "1mo": "1M",
    "1h":  "60",
    "4h":  "240",
    "15m": "15",
}


def _rand(n: int = 12) -> str:
    return "".join(random.choices(string.ascii_lowercase, k=n))


def _frame(msg: dict) -> str:
    raw = json.dumps(msg)
    return f"~m~{len(raw)}~m~{raw}"


def _send(ws: websocket.WebSocket, m: str, p: list) -> None:
    ws.send(_frame({"m": m, "p": p}))


def _parse_messages(raw: str) -> list[dict]:
    """~m~{len}~m~{json} cercevelerini ayristir."""
    msgs = []
    for chunk in re.split(r"~m~\d+~m~", raw):
        chunk = chunk.strip()
        if not chunk:
            continue
        if chunk.startswith("~h~"):
            msgs.append({"_ping": chunk})
            continue
        try:
            msgs.append(json.loads(chunk))
        except Exception:
            pass
    return msgs


def get_hist(
    symbol: str,
    exchange: str,
    n_bars: int = 1300,
    interval: str = "1d",
    timeout: float = 45.0,
) -> pd.DataFrame:
    """
    TradingView'dan OHLCV verisi ceker.

    Returns
    -------
    DataFrame indexed by datetime (UTC), columns: Open High Low Close Volume
    """
    tv_interval = _INTERVAL_MAP.get(interval, "1D")
    chart_sess = "cs_" + _rand()

    ws = websocket.WebSocket()
    ws.connect(
        _TV_WS,
        origin="https://data.tradingview.com",
        host="data.tradingview.com",
        timeout=30,
    )

    _send(ws, "set_auth_token", ["unauthorized_user_token"])
    _send(ws, "chart_create_session", [chart_sess, ""])

    sym_spec = json.dumps({
        "symbol": f"{exchange}:{symbol}",
        "adjustment": "splits",
    })
    _send(ws, "resolve_symbol", [chart_sess, "sym_1", f"={sym_spec}"])
    _send(ws, "create_series", [chart_sess, "s1", "s1", "sym_1", tv_interval, n_bars])

    bars: dict[int, dict] = {}
    deadline = time.monotonic() + timeout
    completed = False

    while time.monotonic() < deadline:
        try:
            ws.settimeout(max(1.0, deadline - time.monotonic()))
            raw = ws.recv()
        except websocket.WebSocketTimeoutException:
            break
        except Exception:
            break

        for msg in _parse_messages(raw):
            # heartbeat
            if "_ping" in msg:
                ping = msg["_ping"]
                ws.send(f"~m~{len(ping)}~m~{ping}")
                continue

            m = msg.get("m", "")

            if m == "timescale_update":
                p = msg.get("p", [])
                if len(p) > 1 and isinstance(p[1], dict):
                    series = p[1].get("s1", {})
                    for bar in series.get("s", []):
                        v = bar.get("v", [])
                        if len(v) >= 5:
                            ts = int(v[0])
                            bars[ts] = {
                                "Open":   float(v[1]),
                                "High":   float(v[2]),
                                "Low":    float(v[3]),
                                "Close":  float(v[4]),
                                "Volume": float(v[5]) if len(v) > 5 else 0.0,
                            }

            elif m == "series_loading":
                pass

            elif m == "series_completed":
                completed = True
                break

            elif m == "symbol_error" or m == "critical_error":
                ws.close()
                raise RuntimeError(f"TradingView hata [{m}]: {msg.get('p', '')}")

        if completed:
            break

    ws.close()

    if not bars:
        raise RuntimeError(
            f"{exchange}:{symbol} icin TradingView'dan veri alinamadi "
            f"(symbol yanlis olabilir veya zaman asimi)."
        )

    df = pd.DataFrame.from_dict(bars, orient="index")
    df.index = pd.to_datetime(df.index, unit="s", utc=True)
    df.index.name = "datetime"
    df = df[["Open", "High", "Low", "Close", "Volume"]].sort_index()
    return df
