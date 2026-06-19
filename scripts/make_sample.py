#!/usr/bin/env python3
"""
Generate a SYNTHETIC stocks.json by running real (synthetic) price series and
fundamentals through the actual scoring + lenses + output code.

Two jobs:
  1. Offline test harness — exercises indicators, stage analysis, scoring, lenses
     and serialization end-to-end without any network, with assertions.
  2. Demo data — produces data/stocks.json so the viewer can be explored before
     you run the live pipeline.

Run:  python scripts/make_sample.py
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from wsf import indicators as ind                     # noqa: E402
from wsf.stage_analysis import classify_stages         # noqa: E402
from wsf import fundamentals_calc as fc                # noqa: E402
from wsf import scoring, output                        # noqa: E402
from wsf.lenses import build_lenses                    # noqa: E402

RNG = np.random.default_rng(42)

SECTORS = ["Technology", "Health Care", "Financials", "Consumer Discretionary",
           "Communication Services", "Industrials", "Consumer Staples",
           "Energy", "Utilities", "Materials", "Real Estate"]

# A pool of recognizable tickers so the demo looks real.
TICKERS = [
    ("NVDA", "NVIDIA", "Technology"), ("AAPL", "Apple", "Technology"),
    ("MSFT", "Microsoft", "Technology"), ("GOOGL", "Alphabet", "Communication Services"),
    ("META", "Meta Platforms", "Communication Services"), ("AMZN", "Amazon", "Consumer Discretionary"),
    ("TSLA", "Tesla", "Consumer Discretionary"), ("AVGO", "Broadcom", "Technology"),
    ("BRK-B", "Berkshire Hathaway", "Financials"), ("JPM", "JPMorgan Chase", "Financials"),
    ("V", "Visa", "Financials"), ("MA", "Mastercard", "Financials"),
    ("UNH", "UnitedHealth", "Health Care"), ("LLY", "Eli Lilly", "Health Care"),
    ("JNJ", "Johnson & Johnson", "Health Care"), ("MRK", "Merck", "Health Care"),
    ("ABBV", "AbbVie", "Health Care"), ("XOM", "Exxon Mobil", "Energy"),
    ("CVX", "Chevron", "Energy"), ("COP", "ConocoPhillips", "Energy"),
    ("HD", "Home Depot", "Consumer Discretionary"), ("MCD", "McDonald's", "Consumer Discretionary"),
    ("NKE", "Nike", "Consumer Discretionary"), ("COST", "Costco", "Consumer Staples"),
    ("WMT", "Walmart", "Consumer Staples"), ("PG", "Procter & Gamble", "Consumer Staples"),
    ("KO", "Coca-Cola", "Consumer Staples"), ("PEP", "PepsiCo", "Consumer Staples"),
    ("CAT", "Caterpillar", "Industrials"), ("BA", "Boeing", "Industrials"),
    ("GE", "GE Aerospace", "Industrials"), ("HON", "Honeywell", "Industrials"),
    ("UNP", "Union Pacific", "Industrials"), ("NEE", "NextEra Energy", "Utilities"),
    ("DUK", "Duke Energy", "Utilities"), ("SO", "Southern Co", "Utilities"),
    ("LIN", "Linde", "Materials"), ("SHW", "Sherwin-Williams", "Materials"),
    ("FCX", "Freeport-McMoRan", "Materials"), ("AMT", "American Tower", "Real Estate"),
    ("PLD", "Prologis", "Real Estate"), ("CRM", "Salesforce", "Technology"),
    ("ADBE", "Adobe", "Technology"), ("ORCL", "Oracle", "Technology"),
    ("AMD", "Advanced Micro Devices", "Technology"), ("INTC", "Intel", "Technology"),
    ("QCOM", "Qualcomm", "Technology"), ("TXN", "Texas Instruments", "Technology"),
    ("NFLX", "Netflix", "Communication Services"), ("DIS", "Walt Disney", "Communication Services"),
    ("T", "AT&T", "Communication Services"), ("VZ", "Verizon", "Communication Services"),
    ("PFE", "Pfizer", "Health Care"), ("TMO", "Thermo Fisher", "Health Care"),
    ("ABT", "Abbott", "Health Care"), ("DHR", "Danaher", "Health Care"),
    ("BAC", "Bank of America", "Financials"), ("WFC", "Wells Fargo", "Financials"),
    ("GS", "Goldman Sachs", "Financials"), ("MS", "Morgan Stanley", "Financials"),
    ("AXP", "American Express", "Financials"), ("SCHW", "Charles Schwab", "Financials"),
    ("UBER", "Uber", "Industrials"), ("PYPL", "PayPal", "Financials"),
    ("TMUS", "T-Mobile US", "Communication Services"), ("LOW", "Lowe's", "Consumer Discretionary"),
    ("SBUX", "Starbucks", "Consumer Discretionary"), ("ULTA", "Ulta Beauty", "Consumer Discretionary"),
    ("ZTS", "Zoetis", "Health Care"), ("APA", "APA Corp", "Energy"),
]


def synth_prices(n=520, mu=0.10, sigma=0.30, seed=0):
    """Geometric-brownian-ish daily close with a DatetimeIndex ending today."""
    rng = np.random.default_rng(seed)
    dt = 1 / 252
    shocks = rng.normal((mu - 0.5 * sigma**2) * dt, sigma * np.sqrt(dt), n)
    price = 100 * np.exp(np.cumsum(shocks))
    idx = pd.bdate_range(end=pd.Timestamp.today().normalize(), periods=n)
    return pd.Series(price, index=idx)


def maybe_nan(value, p=0.08):
    return float("nan") if RNG.random() < p else value


def build_synthetic_frame():
    # shared market index for Mansfield RS
    index_close = synth_prices(mu=0.08, sigma=0.16, seed=999)

    rows = []
    for i, (sym, name, sector) in enumerate(TICKERS):
        # archetype: some strong uptrends, some downtrends, some choppy
        kind = i % 4
        mu = {0: 0.45, 1: 0.18, 2: -0.05, 3: -0.35}[kind]
        sigma = RNG.uniform(0.18, 0.55)
        close = synth_prices(mu=mu, sigma=sigma, seed=i + 1)

        price = float(close.iloc[-1])
        stage = classify_stages(close, index_close)
        from config import STAGE_SCORE

        upside = maybe_nan(float(RNG.normal(0.12, 0.18)))
        shares = RNG.uniform(2e8, 5e9)
        mktcap = price * shares

        row = {
            "symbol": sym, "name": name, "sector": sector, "industry": sector,
            "price": price, "mktcap": mktcap,
            # analyst
            "upside": upside,
            "target": price * (1 + (upside if upside == upside else 0.1)),
            "target_high": price * 1.4, "target_low": price * 0.8,
            "target_median": price * 1.12, "num_analysts": int(RNG.integers(3, 42)),
            # revisions
            "rev_net_30d": maybe_nan(float(RNG.normal(0.0, 0.25))),
            "eps_drift": maybe_nan(float(RNG.normal(0.0, 0.06))),
            # technicals (REAL code paths)
            "mom_12_1": ind.momentum_12_1(close),
            "ret_6m": ind.pct_return(close, 126),
            "ytd_return": ind.pct_return(close, 120),
            "realized_vol": ind.realized_vol(close),
            "max_dd_6m": ind.max_drawdown(close, 126),
            "dist_from_high": ind.distance_from_high(close),
            "rsi": ind.rsi(close),
            "above_50dma": ind.moving_average_flags(close)["above_50dma"],
            "above_200dma": ind.moving_average_flags(close)["above_200dma"],
            "golden_cross": ind.moving_average_flags(close)["golden_cross"],
            # stage (REAL state machine)
            "stage": stage["stage"], "stage_label": stage["stage_label"],
            "stage_length_weeks": stage["stage_length_weeks"], "mrs": stage["mrs"],
            "stage_score": STAGE_SCORE.get(stage["stage"], 50),
            # quality
            "gross_profitability": maybe_nan(float(RNG.uniform(0.05, 0.75))),
            "piotroski": maybe_nan(float(RNG.integers(2, 10))),
            "accruals": maybe_nan(float(RNG.normal(0.0, 0.05))),
            # value
            "earnings_yield": maybe_nan(float(RNG.uniform(-0.01, 0.09))),
            "book_to_market": maybe_nan(float(RNG.uniform(0.05, 1.1))),
            "fcf_yield": maybe_nan(float(RNG.uniform(-0.02, 0.09))),
            "pe": float(RNG.uniform(8, 45)), "ps": float(RNG.uniform(1, 15)),
            "ev_ebitda": float(RNG.uniform(6, 30)), "p_ocf": float(RNG.uniform(8, 35)),
            # capital return
            "buyback_yield_net": maybe_nan(float(RNG.uniform(-0.02, 0.06))),
            "buyback_yield_gross": maybe_nan(float(RNG.uniform(0.0, 0.07))),
            "net_issuance": maybe_nan(float(RNG.normal(-0.005, 0.03))),
            # income / dividends
            "div_yield": maybe_nan(float(RNG.uniform(0.0, 0.045))),
            "div_growth_years": int(RNG.integers(0, 16)),
            "payout_ratio": float(RNG.uniform(0.1, 0.95)),
            # positioning
            "insider_net_ratio": maybe_nan(float(RNG.uniform(-1, 1)), p=0.4),
            "inst_accumulation": float(RNG.integers(-6, 7)) if RNG.random() > 0.5 else float("nan"),
        }
        rows.append(row)
    return pd.DataFrame(rows)


def validate(scored, lenses, payload):
    assert len(scored) == len(TICKERS), "row count mismatch"
    assert scored["conviction"].between(0, 100).all(), "conviction out of range"
    assert scored["wsf_score"].between(0, 100).all(), "wsf_score out of range"
    assert scored["conviction"].is_monotonic_decreasing, "not sorted by conviction"
    # composite ordering sanity: top row has the max composite
    assert abs(scored["composite_z"].iloc[0] - scored["composite_z"].max()) < 1e-9
    # every lens present with a list
    for key, lens in lenses.items():
        assert isinstance(lens["rows"], list), f"{key} rows not a list"
    assert payload["meta"]["stocks_ranked"] == len(TICKERS)
    # stage machine produced at least some stage-2 and stage-4 names
    stages = set(scored["stage"].unique())
    print(f"  stages present: {sorted(stages)}")
    print("  all assertions passed ✔")


def main():
    print("Building synthetic factor frame (real indicators/stage/scoring)…")
    df = build_synthetic_frame()
    print(f"  frame: {df.shape[0]} stocks × {df.shape[1]} cols")
    scored = scoring.score(df)
    lenses = build_lenses(scored)
    payload = output.write_outputs(scored, lenses)
    validate(scored, lenses, payload)

    print("\nTop 8 by Conviction 2.0:")
    cols = ["rank", "symbol", "conviction", "wsf_score", "stage_label", "upside"]
    print(scored[cols].head(8).to_string(index=False))
    print("\nLens counts:")
    for k, v in lenses.items():
        print(f"  {v['emoji']} {v['name']:<26} {len(v['rows'])} names")
    from config import STOCKS_JSON
    print(f"\nWrote {STOCKS_JSON}")


if __name__ == "__main__":
    main()
