"""Markov rejimi + Key Levels sinyallerini birlestirip islem plani uretir."""

from __future__ import annotations

from dataclasses import dataclass, asdict

import numpy as np

from .key_levels import KeyLevelsResult, Zone
from .markov import STATES


@dataclass
class TradePlan:
    verdict: str            # LONG / SHORT / WAIT
    strength: str           # STRONG / NORMAL / WEAK
    combined_signal: float  # [-1, +1]
    markov_signal: float
    kl_signal: float
    price: float
    entry_market: float
    entry_pullback: float | None
    stop: float
    target1: float
    target2: float
    risk_reward: float
    supports: list
    resistances: list
    notes: list

    def to_dict(self) -> dict:
        return asdict(self)


def _dedupe(zones):
    seen, out = set(), []
    for z in zones:
        key = (round(z.top, 2), round(z.bottom, 2))
        if key not in seen:
            seen.add(key)
            out.append(z)
    return out


def _zone_lists(zones: list[Zone], price: float):
    supports = _dedupe(sorted(
        (z for z in zones if z.is_bull and z.top < price),
        key=lambda z: z.top, reverse=True,
    ))
    resistances = _dedupe(sorted(
        (z for z in zones if not z.is_bull and z.bottom > price),
        key=lambda z: z.bottom,
    ))
    return supports, resistances


def build_trade_plan(
    price: float,
    markov: dict,
    kl: KeyLevelsResult,
    w_markov: float = 0.5,
    stop_atr_buffer: float = 0.25,
) -> TradePlan:
    atr = kl.atr if np.isfinite(kl.atr) else price * 0.015
    m_sig = float(np.clip(markov["signal"], -1.0, 1.0))
    combined = w_markov * m_sig + (1.0 - w_markov) * kl.signal

    supports, resistances = _zone_lists(kl.zones, price)
    sup = supports[0] if supports else None
    res = resistances[0] if resistances else None

    notes = [
        f"Markov rejimi: {markov['current_regime']} (sinyal {m_sig:+.3f})",
        f"Key Levels sinyali: {kl.direction} (skor {kl.score:+.2f})",
    ]

    agree = np.sign(m_sig) == np.sign(kl.signal) and m_sig != 0 and kl.signal != 0

    if combined > 0.25:
        verdict = "LONG"
        entry_pullback = sup.top if sup else None
        stop = (sup.bottom - stop_atr_buffer * atr) if sup else price - 1.5 * atr
        t1 = res.bottom if res else price + 1.5 * atr
        t2 = resistances[1].bottom if len(resistances) > 1 else (t1 + 1.5 * atr)
        risk = price - stop
        rr = (t1 - price) / risk if risk > 0 else float("nan")
    elif combined < -0.25:
        verdict = "SHORT"
        entry_pullback = res.bottom if res else None
        stop = (res.top + stop_atr_buffer * atr) if res else price + 1.5 * atr
        t1 = sup.top if sup else price - 1.5 * atr
        t2 = supports[1].top if len(supports) > 1 else (t1 - 1.5 * atr)
        risk = stop - price
        rr = (price - t1) / risk if risk > 0 else float("nan")
    else:
        verdict = "WAIT"
        entry_pullback = None
        stop = t1 = t2 = rr = float("nan")
        if not agree:
            notes.append("Markov ve Key Levels ayni yonde degil — teyit bekleniyor.")

    if verdict != "WAIT":
        strength = "STRONG" if (agree and abs(combined) > 0.5) else \
                   "NORMAL" if abs(combined) > 0.35 else "WEAK"
    else:
        strength = "-"

    fmt = lambda z: {"top": round(z.top, 2), "bottom": round(z.bottom, 2), "kind": z.kind}
    return TradePlan(
        verdict=verdict,
        strength=strength,
        combined_signal=round(float(combined), 4),
        markov_signal=round(m_sig, 4),
        kl_signal=round(kl.signal, 4),
        price=round(price, 2),
        entry_market=round(price, 2),
        entry_pullback=round(entry_pullback, 2) if entry_pullback else None,
        stop=round(stop, 2) if np.isfinite(stop) else float("nan"),
        target1=round(t1, 2) if np.isfinite(t1) else float("nan"),
        target2=round(t2, 2) if np.isfinite(t2) else float("nan"),
        risk_reward=round(rr, 2) if np.isfinite(rr) else float("nan"),
        supports=[fmt(z) for z in supports[:3]],
        resistances=[fmt(z) for z in resistances[:3]],
        notes=notes,
    )
