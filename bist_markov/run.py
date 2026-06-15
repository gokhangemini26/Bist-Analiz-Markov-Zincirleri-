"""CLI: python -m bist_markov.run --tickers XU030F THYAO ASELS [--years 5]"""

from __future__ import annotations

import argparse
import json
import sys

import numpy as np

from .data import fetch_ohlcv
from .key_levels import analyze_key_levels
from .markov import STATES, analyze_markov
from .signals import build_trade_plan


def analyze(ticker: str, years: int = 5, window: int = 20,
            threshold: float = 0.02, backtest: bool = True) -> dict:
    """Dashboard'in cagiracagi tek giris noktasi."""
    df = fetch_ohlcv(ticker, years=years)
    close = df["Close"]
    markov = analyze_markov(close, window=window, threshold=threshold, backtest=backtest)
    kl = analyze_key_levels(df)
    plan = build_trade_plan(float(close.iloc[-1]), markov, kl)
    return {"ticker": ticker, "df": df, "markov": markov, "key_levels": kl, "plan": plan}


def to_payload(result: dict, spark_bars: int = 120) -> dict:
    """JSON-serilestirilebilir cikti (dashboard API icin)."""
    df = result["df"]
    markov = result["markov"]
    kl = result["key_levels"]
    plan = result["plan"]

    fired = [
        {"date": str(idx.date()), "event": col}
        for idx, row in kl.events.tail(15).iterrows()
        for col in kl.events.columns if row[col]
    ]
    tail = df.tail(spark_bars)
    spark = [
        {"date": str(idx.date()), "close": round(float(c), 2)}
        for idx, c in tail["Close"].items()
    ]
    bt = markov.get("backtest")
    safe = lambda x: None if x is None or not np.isfinite(x) else round(float(x), 4)

    return {
        "ticker": result["ticker"],
        "symbol": df.attrs.get("symbol", result["ticker"]),
        "label": df.attrs.get("label", result["ticker"]),
        "asof": str(df.index.max().date()),
        "bars": int(len(df)),
        "price": round(float(df["Close"].iloc[-1]), 2),
        "change_pct": round(float(df["Close"].iloc[-1] / df["Close"].iloc[-2] - 1) * 100, 2),
        "markov": {
            "matrix": [[round(float(v), 4) for v in row] for row in markov["matrix"]],
            "stationary": [round(float(v), 4) for v in markov["stationary"]],
            "forecast": [round(float(v), 4) for v in markov["forecast"]],
            "forecast_steps": markov["forecast_steps"],
            "regime": markov["current_regime"],
            "signal": round(float(markov["signal"]), 4),
            "backtest": {
                "sharpe": safe(bt["sharpe"]),
                "max_drawdown": safe(bt["max_drawdown"]),
                "n_trades": bt["n_trades"],
            } if bt else None,
        },
        "key_levels": {
            "atr": safe(kl.atr),
            "tsi": safe(kl.tsi),
            "tsi_signal": safe(kl.tsi_signal),
            "score": round(kl.score, 2),
            "signal": round(kl.signal, 4),
            "direction": kl.direction,
            "events": fired,
            "zones": [
                {"top": round(z.top, 2), "bottom": round(z.bottom, 2),
                 "is_bull": z.is_bull, "kind": z.kind}
                for z in kl.zones
            ],
        },
        "plan": {k: (None if isinstance(v, float) and not np.isfinite(v) else v)
                 for k, v in plan.to_dict().items()},
        "spark": spark,
    }


def _print_report(result: dict) -> None:
    df = result["df"]
    markov = result["markov"]
    kl = result["key_levels"]
    plan = result["plan"]
    sym = df.attrs.get("symbol", result["ticker"])

    print("=" * 72)
    print(f"  {result['ticker']}  ({sym})  |  {df.index.min().date()} -> {df.index.max().date()}  |  {len(df)} bar")
    print("=" * 72)

    P = markov["matrix"]
    print("\n[1] MARKOV REJIM ANALIZI")
    print(f"    Gecis matrisi:            {STATES[0]:>9s} {STATES[1]:>9s} {STATES[2]:>9s}")
    for i, s in enumerate(STATES):
        row = "  ".join(f"{P[i, j]*100:7.2f}%" for j in range(3))
        print(f"    {s:>22s}  {row}")
    pi = markov["stationary"]
    print(f"    Duragan dagilim: " + "  ".join(f"{s}={p*100:.1f}%" for s, p in zip(STATES, pi)))
    fc = markov["forecast"]
    print(f"    {markov['forecast_steps']}-bar ileri tahmin: " +
          "  ".join(f"{s}={p*100:.1f}%" for s, p in zip(STATES, fc)))
    print(f"    Mevcut rejim: {markov['current_regime']}  |  sinyal: {markov['signal']:+.4f}")
    if "backtest" in markov:
        bt = markov["backtest"]
        sh = f"{bt['sharpe']:.3f}" if np.isfinite(bt["sharpe"]) else "NaN"
        dd = f"{bt['max_drawdown']*100:.1f}%" if np.isfinite(bt["max_drawdown"]) else "NaN"
        print(f"    Walk-forward: Sharpe={sh}  MaxDD={dd}  ({bt['n_trades']} islem)")

    print("\n[2] KEY LEVELS ANALIZI (Bjorgum port)")
    print(f"    ATR: {kl.atr:.2f}  |  TSI: {kl.tsi:.2f} / sinyal {kl.tsi_signal:.2f}")
    recent = kl.events.tail(10)
    fired = [(str(idx.date()), col) for idx, row in recent.iterrows()
             for col in kl.events.columns if row[col]]
    if fired:
        print("    Son 10 bar olaylari:")
        for d, ev in fired[-8:]:
            print(f"      {d}  {ev}")
    else:
        print("    Son 10 barda olay yok.")
    print(f"    Skor: {kl.score:+.2f}  |  sinyal: {kl.signal:+.3f}  |  yon: {kl.direction}")

    print("\n[3] BIRLESIK SINYAL & ISLEM PLANI")
    print(f"    KARAR: {plan.verdict}  ({plan.strength})  |  birlesik sinyal: {plan.combined_signal:+.3f}")
    print(f"    Fiyat: {plan.price}")
    if plan.verdict != "WAIT":
        pb = plan.entry_pullback if plan.entry_pullback else "-"
        print(f"    Giris (piyasa): {plan.entry_market}   Giris (geri cekilme): {pb}")
        print(f"    Stop: {plan.stop}   Hedef1: {plan.target1}   Hedef2: {plan.target2}   R/R: {plan.risk_reward}")
    if plan.supports:
        print("    Destekler:  " + "  ".join(f"[{z['bottom']}-{z['top']}]" for z in plan.supports))
    if plan.resistances:
        print("    Direncler:  " + "  ".join(f"[{z['bottom']}-{z['top']}]" for z in plan.resistances))
    for nt in plan.notes:
        print(f"    - {nt}")
    print()


def main() -> int:
    parser = argparse.ArgumentParser(prog="bist-markov")
    parser.add_argument("--tickers", nargs="+", default=["XU030F"])
    parser.add_argument("--years", type=int, default=5)
    parser.add_argument("--window", type=int, default=20)
    parser.add_argument("--threshold", type=float, default=0.02)
    parser.add_argument("--no-backtest", action="store_true")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()

    if args.json:
        payloads, errors = [], []
        for ticker in args.tickers:
            try:
                result = analyze(ticker, years=args.years, window=args.window,
                                 threshold=args.threshold, backtest=not args.no_backtest)
                payloads.append(to_payload(result))
            except Exception as exc:
                errors.append({"ticker": ticker, "error": str(exc)})
        out = json.dumps({"results": payloads, "errors": errors}, ensure_ascii=False)
        sys.stdout.buffer.write((out + "\n").encode("utf-8"))
        return 0

    summary = []
    for ticker in args.tickers:
        try:
            result = analyze(ticker, years=args.years, window=args.window,
                             threshold=args.threshold, backtest=not args.no_backtest)
        except Exception as exc:
            print(f"\n! {ticker}: {exc}")
            continue
        _print_report(result)
        plan = result["plan"]
        summary.append((ticker, plan.verdict, plan.strength, plan.combined_signal))

    if len(summary) > 1:
        print("=" * 72)
        print("  OZET")
        for t, v, s, c in summary:
            print(f"    {t:<10s} {v:<6s} {s:<7s} sinyal={c:+.3f}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
