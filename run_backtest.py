#!/usr/bin/env python3
"""Live backtest of the price-based factors over the S&P 500.

    python run_backtest.py

By default this now runs SURVIVORSHIP-BIAS-FREE: it reconstructs which stocks
were actually in the S&P 500 on each historical date (free, from Wikipedia) and
only holds index members as of each rebalance. Set WSF_BT_SURVIVORSHIP=0 to fall
back to the (biased) current-universe mode for comparison.

Env knobs:
  WSF_BT_START=2010-01-01     history start
  WSF_BT_QUANTILE=0.2         top fraction held (0.2 = top quintile)
  WSF_BT_COST=10              transaction cost in bps per side
  WSF_BT_SURVIVORSHIP=0       disable point-in-time membership (biased mode)
  WSF_LIMIT=50                cap universe size (faster test)

Outputs data/backtest.png, data/backtest.html, data/backtest_returns.csv.
Needs live internet (works in Claude Code / your terminal; not in the sandbox).
"""
import os
import pandas as pd

from config import DATA_DIR
from wsf import backtest as bt
from wsf.universe import get_universe


def main():
    start = os.environ.get("WSF_BT_START", "2010-01-01")
    quantile = float(os.environ.get("WSF_BT_QUANTILE", "0.2"))
    cost = float(os.environ.get("WSF_BT_COST", "10"))
    survivorship = os.environ.get("WSF_BT_SURVIVORSHIP", "1") != "0"
    limit = int(os.environ["WSF_LIMIT"]) if os.environ.get("WSF_LIMIT") else None

    membership = None
    if survivorship:
        from wsf.sp500_history import load_membership
        print("Reconstructing point-in-time S&P 500 membership (GitHub → Wikipedia)…")
        membership = load_membership()
        if membership is not None:
            tickers = sorted(membership.all_tickers(start))
            print(f"  {len(tickers)} distinct tickers were S&P 500 members at some point since {start}")
        else:
            print("  ⚠ membership reconstruction failed on all sources; "
                  "falling back to CURRENT universe (survivorship-BIASED)")

    if membership is None:
        tickers = get_universe()["symbol"].tolist()

    if limit:
        tickers = tickers[:limit]

    print(f"Loading prices for {len(tickers)} tickers since {start} (this can take a few minutes)…")
    prices = bt.load_price_panel(tickers, start=start).dropna(axis=1, how="all")
    requested, got = len(tickers), prices.shape[1]
    coverage = got / requested if requested else 0
    print(f"  price coverage: {got}/{requested} tickers ({coverage*100:.0f}%) "
          f"— missing names are mostly delisted tickers Yahoo no longer serves")

    spy = None
    try:
        spy = bt.load_price_panel(["SPY"], start=start)["SPY"]
    except Exception as e:
        print(f"  SPY load skipped: {e}")

    results = bt.run_all(prices, spy=spy, quantile=quantile, cost_bps=cost, membership=membership)
    mode = ("survivorship-bias-free (point-in-time S&P 500 membership)"
            if membership is not None else "current universe (survivorship-biased)")
    params = {"start": start, "quantile": quantile, "cost_bps": cost,
              "mode": mode, "coverage": coverage}
    png = bt.plot_equity(results, DATA_DIR / "backtest.png")
    bt.html_report(results, png, DATA_DIR / "backtest.html", params)
    pd.DataFrame({k: v["returns"] for k, v in results.items()}).to_csv(DATA_DIR / "backtest_returns.csv")

    print(f"\nMode: {mode}")
    print(bt.metrics_table(results).to_string(
        formatters={c: (lambda x: f"{x*100:.1f}%") for c in
                    ["CAGR", "Vol", "MaxDD", "Excess CAGR", "Hit Rate"]}))
    print(f"\nWrote {DATA_DIR/'backtest.html'} and backtest.png")


if __name__ == "__main__":
    main()
