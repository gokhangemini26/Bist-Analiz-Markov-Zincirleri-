"""Bjorgum Key Levels (Pine v5) cekirdek mantiginin Python portu.

Kaynak: 'Bjorgum Key Levels' © Bjorgum (MPL 2.0). Grafik cizimleri haric;
sinyal ureten cekirdek port edildi:

- Heikin-Ashi govde kaynakli pivot high/low tespiti (left/right)
- ATR tabanli destek/direnc zonlari (nPiv adet high + nPiv adet low)
- Zon flip mantigi: kapanis zonu asarsa zon bull/bear el degistirir
- resBreak / supBreak, breakOut / breakDwn (tum zonlarin ustu/alti)
- False break (bear trap / bull trap) tespiti
- Zon ici tepki mumlari (bullCheck / bearCheck)
- Bjorgum TSI curl (momentum donusu zon uzerinde)

Cikti: bar-bazli olay tablosu + guncel zon listesi + long/short skoru.
"""

from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np
import pandas as pd


# ---------------------------- yardimcilar ---------------------------- #

def ema(s: pd.Series, length: int) -> pd.Series:
    return s.ewm(span=length, adjust=False).mean()


def rma(s: pd.Series, length: int) -> pd.Series:
    return s.ewm(alpha=1.0 / length, adjust=False).mean()


def atr_series(df: pd.DataFrame, length: int = 30) -> pd.Series:
    pc = df["Close"].shift(1)
    tr = pd.concat(
        [df["High"] - df["Low"], (df["High"] - pc).abs(), (df["Low"] - pc).abs()],
        axis=1,
    ).max(axis=1)
    return rma(tr, length)


def tsi_series(close: pd.Series, short: int = 5, long: int = 25, signal: int = 14):
    mom = close.diff()
    num = ema(ema(mom, long), short)
    den = ema(ema(mom.abs(), long), short)
    tsi = 100 * num / den.replace(0, np.nan)
    return tsi, ema(tsi, signal)


def heikin_ashi_bodies(df: pd.DataFrame):
    o = df["Open"].to_numpy()
    c = df["Close"].to_numpy()
    h = df["High"].to_numpy()
    l = df["Low"].to_numpy()
    ha_close = (o + h + l + c) / 4.0
    ha_open = np.empty_like(ha_close)
    ha_open[0] = (o[0] + c[0]) / 2.0
    for i in range(1, len(ha_close)):
        ha_open[i] = (ha_open[i - 1] + ha_close[i - 1]) / 2.0
    return np.maximum(ha_open, ha_close), np.minimum(ha_open, ha_close)


# ------------------------------ zonlar ------------------------------ #

@dataclass
class Zone:
    top: float
    bottom: float
    is_bull: bool          # True: destek (fiyat ustunde), False: direnc
    kind: str              # 'H' pivot high, 'L' pivot low
    born: int              # zonun olustugu bar indeksi
    flips: int = 0

    def overlaps(self, other: "Zone") -> bool:
        return (other.top > self.bottom and other.top < self.top) or \
               (other.bottom < self.top and other.bottom > self.bottom) or \
               (other.top >= self.top and other.bottom <= self.bottom) or \
               (other.bottom >= self.bottom and other.top <= self.top)


EVENT_COLS = [
    "res_break", "sup_break", "breakout", "breakdown",
    "false_break_bull", "false_break_bear",
    "bull_check", "bear_check", "curl_bull", "curl_bear",
]


@dataclass
class KeyLevelsResult:
    events: pd.DataFrame
    zones: list = field(default_factory=list)
    score: float = 0.0
    signal: float = 0.0          # [-1, +1]
    direction: str = "NEUTRAL"   # LONG / SHORT / NEUTRAL
    atr: float = float("nan")
    tsi: float = float("nan")
    tsi_signal: float = float("nan")


# ------------------------------ motor ------------------------------- #

def analyze_key_levels(
    df: pd.DataFrame,
    left: int = 20,
    right: int = 15,
    n_piv: int = 4,
    atr_len: int = 30,
    mult: float = 0.5,
    per: float = 5.0,
    lookback: int = 2,
    swing: int = 5,
    align_zones: bool = True,
    tsi_short: int = 5,
    tsi_long: int = 25,
    tsi_sig: int = 14,
    signal_window: int = 10,
    decay: float = 0.85,
) -> KeyLevelsResult:
    n = len(df)
    close = df["Close"].to_numpy()
    high = df["High"].to_numpy()
    low = df["Low"].to_numpy()
    open_ = df["Open"].to_numpy()

    atr = atr_series(df, atr_len).to_numpy()
    tsi, tsl = tsi_series(df["Close"], tsi_short, tsi_long, tsi_sig)
    tsi = tsi.to_numpy()
    tsl = tsl.to_numpy()
    src_high, src_low = heikin_ashi_bodies(df)

    high_zones: list[Zone] = []
    low_zones: list[Zone] = []
    track_high = np.full(n, float(n_piv))
    track_lows = np.full(n, float(n_piv))
    events = pd.DataFrame(False, index=df.index, columns=EVENT_COLS)

    th, tl_ = float(n_piv), float(n_piv)

    def _align(z: Zone):
        for other in high_zones + low_zones:
            if other is z:
                continue
            if z.overlaps(other):
                z.top, z.bottom = other.top, other.bottom
                return

    def _false_break(track: np.ndarray, t: int):
        d = u = False
        cur = track[t]
        if t >= lookback + 1:
            for i in range(1, lookback + 1):
                if track[t - i] < cur and track[t - i - 1] >= cur and track[t - 1] < cur:
                    d = True
                if track[t - i] > cur and track[t - i - 1] <= cur and track[t - 1] > cur:
                    u = True
        return d, u

    start = left + right + 1
    for t in range(n):
        # --- pivot onayi (right bar gecikmeli) --- #
        p = t - right
        if t >= start and p - left >= 0:
            win_h = src_high[p - left: p + right + 1]
            win_l = src_low[p - left: p + right + 1]
            band = min(atr[p] * mult, close[p] * per / 100.0) / 2.0 if np.isfinite(atr[p]) else np.nan
            if np.isfinite(band):
                if src_high[p] >= win_h.max():
                    z = Zone(src_high[p] + band, src_high[p] - band, False, "H", t)
                    if align_zones:
                        _align(z)
                    high_zones.insert(0, z)
                    if len(high_zones) > n_piv:
                        high_zones.pop()
                if src_low[p] <= win_l.min():
                    z = Zone(src_low[p] + band, src_low[p] - band, True, "L", t)
                    if align_zones:
                        _align(z)
                    low_zones.insert(0, z)
                    if len(low_zones) > n_piv:
                        low_zones.pop()

        # --- zon flipleri --- #
        c = close[t]
        for z in high_zones:
            if c > z.top and not z.is_bull:
                z.is_bull = True
                z.flips += 1
                th += 1
            elif c < z.bottom and z.is_bull:
                z.is_bull = False
                z.flips += 1
                th -= 1
        for z in low_zones:
            if c > z.top and not z.is_bull:
                z.is_bull = True
                z.flips += 1
                tl_ += 1
            elif c < z.bottom and z.is_bull:
                z.is_bull = False
                z.flips += 1
                tl_ -= 1
        track_high[t] = th
        track_lows[t] = tl_

        if t == 0 or not (high_zones or low_zones):
            continue

        # --- kirilim olaylari --- #
        move_above = track_high[t] > track_high[t - 1]
        move_below = track_lows[t] < track_lows[t - 1]
        res_break = (track_lows[t] > track_lows[t - 1]) or move_above
        sup_break = (track_high[t] < track_high[t - 1]) or move_below

        all_zones = high_zones + low_zones
        above = sum(1 for z in all_zones if z.is_bull)
        total = len(all_zones)

        w0 = max(0, t - right + 1)
        is_highest = c == close[w0: t + 1].max()
        is_lowest = c == close[w0: t + 1].min()

        breakout = move_above and is_highest and above == total
        breakdown = move_below and is_lowest and above == 0

        # --- false break --- #
        dh, uh = _false_break(track_high, t)
        dl, ul = _false_break(track_lows, t)
        s0 = max(0, t - swing + 1)
        was_lows = any(
            close[j] == close[max(0, j - swing + 1): j + 1].min()
            for j in range(max(0, t - lookback), t + 1)
        )
        was_high = any(
            close[j] == close[max(0, j - swing + 1): j + 1].max()
            for j in range(max(0, t - lookback), t + 1)
        )
        false_break_bull = was_lows and (dh or dl)
        false_break_bear = was_high and (uh or ul)

        # --- zon ici tepki + TSI curl --- #
        touched = [z for z in all_zones if low[t] < z.top and high[t] > z.bottom]
        touch_bull = any(z.is_bull for z in touched)
        touch_bear = any(not z.is_bull for z in touched)

        prev_res = bool(events.iloc[t - 1]["res_break"]) if t >= 1 else False
        prev_sup = bool(events.iloc[t - 1]["sup_break"]) if t >= 1 else False
        bull_check = (not res_break) and (not prev_res) and touch_bull and c > open_[t]
        bear_check = (not sup_break) and (not prev_sup) and touch_bear and c < open_[t]

        curl_bull = curl_bear = False
        if t >= 1 and np.isfinite(tsi[t]) and np.isfinite(tsl[t]):
            if tsi[t] > tsi[t - 1] and tsi[t] < tsl[t] and touch_bull:
                curl_bull = True
            if tsi[t] < tsi[t - 1] and tsi[t] > tsl[t] and touch_bear:
                curl_bear = True

        events.iloc[t] = [
            res_break, sup_break, breakout, breakdown,
            false_break_bull, false_break_bear,
            bull_check, bear_check, curl_bull, curl_bear,
        ]

    # --------------------- skor / sinyal sentezi --------------------- #
    weights = {
        "breakout": 2.0, "breakdown": -2.0,
        "res_break": 1.0, "sup_break": -1.0,
        "false_break_bull": 1.5, "false_break_bear": -1.5,
        "bull_check": 0.75, "bear_check": -0.75,
        "curl_bull": 0.5, "curl_bear": -0.5,
    }
    score = 0.0
    tail = events.tail(signal_window)
    for age, (_, row) in enumerate(reversed(list(tail.iterrows()))):
        w = decay ** age
        for col, wt in weights.items():
            if row[col]:
                score += wt * w

    signal = float(np.clip(score / 3.0, -1.0, 1.0))
    direction = "LONG" if signal > 0.15 else "SHORT" if signal < -0.15 else "NEUTRAL"

    return KeyLevelsResult(
        events=events,
        zones=high_zones + low_zones,
        score=score,
        signal=signal,
        direction=direction,
        atr=float(atr[-1]),
        tsi=float(tsi[-1]) if np.isfinite(tsi[-1]) else float("nan"),
        tsi_signal=float(tsl[-1]) if np.isfinite(tsl[-1]) else float("nan"),
    )
