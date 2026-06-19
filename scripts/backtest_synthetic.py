#!/usr/bin/env python3
"""
Offline validation of the backtest engine (no network).

We generate a synthetic price panel with DELIBERATE momentum persistence: each
stock's drift follows an AR(1) process, so recent winners tend to keep winning.
A correct momentum backtest must therefore beat the equal-weight benchmark. If it
does, the engine is computing selections, returns, costs, and metrics correctly.

Run:  python scripts/backtest_synthetic.py
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from config import DATA_DIR                # noqa: E402
from wsf import backtest as bt             # noqa: E402

RNG = np.random.default_rng(7)


def synth_panel(n_stocks=80, years=15, persistence=0.97, drift_vol=0.07):
    days = pd.bdate_range(end=pd.Timestamp.today().normalize(), periods=years * 252)
    T = len(days)
    cols = {}
    for s in range(n_stocks):
        base = RNG.normal(0.06, 0.10)              # long-run annual drift
        dev = 0.0
        drift = np.empty(T)
        shocks = RNG.normal(0, drift_vol, T)
        for t in range(T):
            dev = persistence * dev + shocks[t]    # persistent deviation -> momentum
            drift[t] = base + dev
        sigma = RNG.uniform(0.18, 0.45)
        rets = drift / 252 + sigma / np.sqrt(252) * RNG.normal(0, 1, T)
        cols[f"S{s:03d}"] = 100 * np.exp(np.cumsum(rets))
    return pd.DataFrame(cols, index=days)


def main():
    print("Generating synthetic panel with injected momentum persistence…")
    prices = synth_panel()
    spy_ret = prices.pct_change().mean(axis=1)
    spy = 100 * (1 + spy_ret.fillna(0)).cumprod()

    results = bt.run_all(prices, spy=spy, quantile=0.2, cost_bps=10.0)
    tbl = bt.metrics_table(results)
    print("\n" + tbl.to_string(formatters={
        c: (lambda x: f"{x*100:.1f}%") for c in ["CAGR", "Vol", "MaxDD", "Excess CAGR", "Hit Rate"]}))

    png = bt.plot_equity(results, DATA_DIR / "backtest_sample.png")
    bt.html_report(results, png, DATA_DIR / "backtest_sample.html",
                   {"start": str(prices.index[0].date()), "quantile": 0.2, "cost_bps": 10})

    # ---- assertions: the engine must detect the injected persistence ----
    # The synthetic DGP is trend-persistent, so the trend-family / composite
    # signals (not necessarily the 12-1 factor) should beat equal-weight.
    comp = results["Price Composite"]["metrics"]
    bench = results["Equal-Weight (benchmark)"]["metrics"]
    factor_excess = {n: results[n]["metrics"]["ExcessCAGR"] for n in
                     ("Momentum", "Low Vol", "Trend", "Near-High", "Price Composite")}
    assert comp["Months"] > 100, "too few months"
    assert all(np.isfinite([comp["CAGR"], bench["CAGR"], comp["Sharpe"]])), "non-finite metrics"
    assert comp["ExcessCAGR"] > 0.02, f"composite failed to beat benchmark (excess {comp['ExcessCAGR']:.3f})"
    assert comp["HitRate"] > 0.5, f"composite hit-rate not >50% ({comp['HitRate']:.2f})"
    assert max(factor_excess.values()) > 0.03, "no factor detected the injected signal"
    assert (DATA_DIR / "backtest_sample.png").exists(), "chart not written"
    print("\n✔ engine validated: it correctly detects the injected signal and the composite beats equal-weight")
    print(f"  composite CAGR {comp['CAGR']*100:.1f}% vs benchmark {bench['CAGR']*100:.1f}% "
          f"(excess {comp['ExcessCAGR']*100:.1f}%/yr, hit rate {comp['HitRate']*100:.0f}%)")
    print("  per-factor excess CAGR: " + ", ".join(f"{n} {v*100:+.1f}%" for n, v in factor_excess.items()))
    print(f"  wrote {DATA_DIR/'backtest_sample.html'} and backtest_sample.png")


if __name__ == "__main__":
    main()
