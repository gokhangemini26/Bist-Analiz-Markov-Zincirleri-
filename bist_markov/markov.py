"""Gozlemlenebilir Markov rejim modeli (markov-hedge-fund-method uyarlamasi).

Her bari 20-barlik yuvarlanan getiriyle Bull(2)/Bear(0)/Sideways(1) olarak
etiketler, 3x3 gecis matrisini MLE sayimiyla kurar, duragan dagilimi cozer
ve walk-forward backtest kosar.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

STATES = ["Bear", "Sideways", "Bull"]


def label_regimes(close: pd.Series, window: int = 20, threshold: float = 0.02) -> pd.Series:
    rolling_return = close.pct_change(window)
    labels = pd.Series(1, index=close.index, dtype=int)
    labels[rolling_return > threshold] = 2
    labels[rolling_return < -threshold] = 0
    return labels[rolling_return.notna()]


def build_transition_matrix(labels: pd.Series) -> np.ndarray:
    counts = np.zeros((3, 3), dtype=float)
    arr = labels.to_numpy()
    for i in range(len(arr) - 1):
        counts[arr[i], arr[i + 1]] += 1
    row_sums = counts.sum(axis=1, keepdims=True)
    row_sums[row_sums == 0] = 1.0
    return counts / row_sums


def stationary_distribution(P: np.ndarray) -> np.ndarray:
    eigvals, eigvecs = np.linalg.eig(P.T)
    idx = np.argmin(np.abs(eigvals - 1.0))
    vec = np.abs(np.real(eigvecs[:, idx]))
    return vec / vec.sum()


def n_step_forecast(P: np.ndarray, current_state: int, n: int) -> np.ndarray:
    return np.linalg.matrix_power(P, n)[current_state]


def signal_from_matrix(P: np.ndarray, current_state: int) -> float:
    return float(P[current_state, 2] - P[current_state, 0])


def walk_forward_backtest(close: pd.Series, labels: pd.Series, min_train: int = 252) -> dict:
    daily_returns = close.pct_change().dropna()
    common = labels.index.intersection(daily_returns.index)
    labels = labels.loc[common]
    daily_returns = daily_returns.loc[common]

    if len(labels) < min_train + 30:
        return {"sharpe": float("nan"), "max_drawdown": float("nan"), "n_trades": 0}

    strategy_returns = []
    for t in range(min_train, len(labels) - 1):
        P_t = build_transition_matrix(labels.iloc[:t])
        position = float(np.sign(signal_from_matrix(P_t, int(labels.iloc[t]))))
        strategy_returns.append(position * float(daily_returns.iloc[t + 1]))

    sr = np.array(strategy_returns, dtype=float)
    std = sr.std(ddof=1)
    sharpe = float(sr.mean() / std * np.sqrt(252)) if std and np.isfinite(std) else float("nan")

    equity = (1.0 + sr).cumprod()
    running_max = np.maximum.accumulate(equity)
    drawdown = (equity - running_max) / running_max
    max_dd = float(drawdown.min()) if len(drawdown) else float("nan")
    return {"sharpe": sharpe, "max_drawdown": max_dd, "n_trades": int(len(sr))}


def analyze_markov(close: pd.Series, window: int = 20, threshold: float = 0.02,
                   forecast_steps: int = 5, backtest: bool = True) -> dict:
    labels = label_regimes(close, window=window, threshold=threshold)
    P = build_transition_matrix(labels)
    pi = stationary_distribution(P)
    current = int(labels.iloc[-1])
    sig = signal_from_matrix(P, current)
    out = {
        "labels": labels,
        "matrix": P,
        "stationary": pi,
        "current_state": current,
        "current_regime": STATES[current],
        "signal": sig,
        "forecast": n_step_forecast(P, current, forecast_steps),
        "forecast_steps": forecast_steps,
    }
    if backtest:
        out["backtest"] = walk_forward_backtest(close, labels)
    return out
