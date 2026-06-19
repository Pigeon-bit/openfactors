#!/usr/bin/env python3
"""
Focused unit tests for the fundamental calculators, using crafted statement
frames (yfinance orientation: line items = index, dates = columns, newest first).

Run:  python tests/test_units.py     (plain asserts, no pytest needed)
"""
from __future__ import annotations

import math
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from wsf import fundamentals_calc as fc          # noqa: E402

COLS = [2025, 2024, 2023]


def _df(d):
    return pd.DataFrame(d, index=list(d.keys()) and None).T if False else pd.DataFrame.from_dict(
        d, orient="index", columns=COLS[: len(next(iter(d.values())))])


def test_gross_profitability():
    inc = _df({"Total Revenue": [1000, 900], "Gross Profit": [400, 360]})
    bal = _df({"Total Assets": [2000, 1800]})
    gp = fc.gross_profitability(inc, bal)
    assert abs(gp - 0.20) < 1e-9, gp
    print("  gross_profitability ✔", round(gp, 4))


def test_net_issuance():
    assert abs(fc.net_issuance(100, 110) - (100 / 110 - 1)) < 1e-9
    assert math.isnan(fc.net_issuance(100, 0))
    print("  net_issuance ✔")


def test_buyback_yield():
    cf = _df({"Repurchase Of Capital Stock": [-1e9, -5e8],
              "Issuance Of Capital Stock": [2e8, 1e8]})
    out = fc.buyback_yield(cf, market_cap=1e11)
    assert abs(out["buyback_yield_gross"] - 0.01) < 1e-9, out
    assert abs(out["buyback_yield_net"] - 0.008) < 1e-9, out   # (1e9 - 2e8)/1e11
    print("  buyback_yield ✔", out)


def test_valuation():
    inc = _df({"Total Revenue": [1000], "Net Income": [100], "EBITDA": [250]})
    bal = _df({"Total Debt": [200], "Cash And Cash Equivalents": [50],
               "Common Stock Equity": [600]})
    cf = _df({"Operating Cash Flow": [180], "Free Cash Flow": [150]})
    v = fc.valuation_multiples(inc, bal, cf, market_cap=2000)
    assert abs(v["pe"] - 20) < 1e-9, v
    assert abs(v["ps"] - 2) < 1e-9, v
    assert abs(v["earnings_yield"] - 0.05) < 1e-9, v
    assert abs(v["fcf_yield"] - 0.075) < 1e-9, v
    # EV = 2000 + 200 - 50 = 2150; /250 = 8.6
    assert abs(v["ev_ebitda"] - 8.6) < 1e-9, v
    print("  valuation_multiples ✔", {k: round(x, 3) for k, x in v.items()})


def test_piotroski_improving_vs_deteriorating():
    # Improving company: rising ROA, positive CFO>NI, falling leverage, rising
    # current ratio, no dilution, rising margin & turnover.
    inc_up = _df({"Net Income": [150, 100, 80], "Total Revenue": [1200, 1000, 900],
                  "Gross Profit": [540, 400, 340]})
    bal_up = _df({"Total Assets": [2000, 1900, 1800],
                  "Long Term Debt": [200, 300, 350],
                  "Current Assets": [900, 700, 650],
                  "Current Liabilities": [400, 420, 430],
                  "Share Issued": [1000, 1000, 1000]})
    cf_up = _df({"Operating Cash Flow": [200, 130, 100]})
    f_up = fc.piotroski_fscore(inc_up, bal_up, cf_up)

    inc_dn = _df({"Net Income": [-20, 60, 90], "Total Revenue": [800, 1000, 1100],
                  "Gross Profit": [240, 360, 440]})
    bal_dn = _df({"Total Assets": [2000, 1900, 1800],
                  "Long Term Debt": [500, 350, 300],
                  "Current Assets": [500, 700, 750],
                  "Current Liabilities": [600, 420, 400],
                  "Share Issued": [1100, 1000, 1000]})
    cf_dn = _df({"Operating Cash Flow": [-30, 80, 120]})
    f_dn = fc.piotroski_fscore(inc_dn, bal_dn, cf_dn)

    assert f_up >= 7, f"expected strong F-score, got {f_up}"
    assert f_dn <= 3, f"expected weak F-score, got {f_dn}"
    print(f"  piotroski ✔  improving={f_up}  deteriorating={f_dn}")


def test_graceful_missing():
    # Empty frames must not raise, must return NaN/None-ish.
    empty = pd.DataFrame()
    assert math.isnan(fc.gross_profitability(empty, empty))
    assert math.isnan(fc.piotroski_fscore(empty, empty, empty))
    assert math.isnan(fc.buyback_yield(empty, 1e9)["buyback_yield_net"])
    print("  graceful degradation ✔")


if __name__ == "__main__":
    for fn in [test_gross_profitability, test_net_issuance, test_buyback_yield,
               test_valuation, test_piotroski_improving_vs_deteriorating,
               test_graceful_missing]:
        fn()
    print("\nAll unit tests passed ✔")
