#!/usr/bin/env python3
"""
Regression test for the delisting / data-artifact bug found in survivorship-free
mode: delisted tickers and bad prices were manufacturing phantom returns that
blew up the equal-weight benchmark and momentum sleeve (impossible 196%/308%
annualized vol). Verifies the cleaning guards fix it.

Run:  python tests/test_backtest_clean.py
"""
from __future__ import annotations

import math
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from wsf import backtest as bt          # noqa: E402

RNG = np.random.default_rng(11)
ANN = math.sqrt(12)


def _monthly_panel(n=30, months=72):
    idx = pd.date_range("2015-01-31", periods=months, freq="ME")
    cols = {}
    for s in range(n):
        r = RNG.normal(0.007, 0.05, months)
        cols[f"S{s:03d}"] = 100 * np.exp(np.cumsum(r))
    return pd.DataFrame(cols, index=idx)


def test_cleaning_kills_artifacts():
    mp = _monthly_panel()
    # Inject the two classic artifacts:
    mp.iloc[30, 0] = 0.001                  # penny/dead-data blip (delisting-style)
    mp.iloc[40, 1] = mp.iloc[39, 1] * 50    # reused-ticker / bad-split 50x spike

    raw = bt.monthly_returns(mp, min_price=0.0, max_abs=1e9)     # ~no cleaning
    clean = bt.monthly_returns(mp, min_price=1.0, max_abs=2.0)   # the fix

    raw_vol = raw.mean(axis=1).std() * ANN
    clean_vol = clean.mean(axis=1).std() * ANN
    assert raw_vol > 1.0, f"expected the artifact to blow up the raw benchmark, got {raw_vol:.2f}"
    assert clean_vol < 0.5, f"cleaned benchmark vol still unreasonable: {clean_vol:.2f}"
    print(f"  cleaning kills artifacts ✔  (benchmark vol {raw_vol*100:.0f}% raw → {clean_vol*100:.1f}% cleaned)")


def test_runall_finite_with_bad_tickers():
    # daily panel; corrupt one ticker for a whole month (penny) and another (spike)
    days = pd.bdate_range("2016-01-01", periods=1800)
    cols = {f"S{s:02d}": 100 * np.exp(np.cumsum(RNG.normal(0.0004, 0.012, len(days))))
            for s in range(25)}
    prices = pd.DataFrame(cols, index=days)
    jan2018 = (prices.index >= "2018-01-01") & (prices.index < "2018-02-01")
    prices.loc[jan2018, "S00"] = 0.002                      # dead/penny month
    prices.loc[prices.index[900], "S01"] *= 60              # one-day 60x spike

    res = bt.run_all(prices, quantile=0.2, cost_bps=10)
    for name, d in res.items():
        v = d["metrics"]["Vol"]
        assert np.isfinite(v) and v < 1.0, f"{name} vol unreasonable: {v}"
    print("  run_all stays finite & sane with corrupted tickers ✔  "
          f"(benchmark vol {res['Equal-Weight (benchmark)']['metrics']['Vol']*100:.0f}%)")


if __name__ == "__main__":
    test_cleaning_kills_artifacts()
    test_runall_finite_with_bad_tickers()
    print("\nAll backtest-cleaning tests passed ✔")
