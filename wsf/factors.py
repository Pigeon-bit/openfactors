"""
Assemble the raw per-stock factor table that scoring.py consumes.

This is the one module that wires together the network fetchers with the pure
calculators. The output is a tidy DataFrame: one row per ticker, one column per
raw factor (pre-scoring). Live fetching happens here; the sample generator builds
an equivalent frame from synthetic data so the rest of the pipeline is identical.
"""
from __future__ import annotations

import math
import sys
import time

import numpy as np
import pandas as pd

from config import STAGE_SCORE, ENABLE_13F
from . import fetch, indicators as ind
from .stage_analysis import classify_stages
from . import fundamentals_calc as fc

NAN = float("nan")


def _ytd_return(close: pd.Series) -> float:
    s = pd.Series(close).dropna()
    if len(s) < 2:
        return NAN
    if not isinstance(s.index, pd.DatetimeIndex):
        s.index = pd.to_datetime(s.index)
    year = s.index[-1].year
    ytd = s[s.index.year == year]
    if len(ytd) < 2:
        return NAN
    return float(s.iloc[-1] / ytd.iloc[0] - 1.0)


def compute_one(sym: str, name: str, sector: str,
                index_close: pd.Series, cik_map: dict) -> dict | None:
    """Fetch + compute every raw factor for a single ticker."""
    t = fetch.ticker(sym)
    info = fetch.fetch_info(t)
    prices = fetch.fetch_prices(t)
    if prices.empty or "Close" not in prices:
        return None
    close = prices["Close"].dropna()
    if len(close) < 60:
        return None

    price = info["price"] if not math.isnan(info["price"]) else float(close.iloc[-1])
    mcap = info["market_cap"]

    analyst = fetch.fetch_analyst(t, price)
    revisions = fetch.fetch_revisions(t, info["num_analysts"])
    insider = fetch.fetch_insider(t)
    shares = fetch.fetch_shares_change(t)
    divs = fetch.fetch_dividends(t, price)
    stmts = fetch.fetch_statements(t)

    stage = classify_stages(close, index_close)
    maflags = ind.moving_average_flags(close)

    # Capital return
    bb = fc.buyback_yield(stmts["cashflow"], mcap)
    bb_net = bb["buyback_yield_net"]
    if math.isnan(bb_net) and not math.isnan(mcap) and mcap > 0:
        sec_bb = fetch.sec_buyback_latest(cik_map.get(sym, ""))
        if not math.isnan(sec_bb):
            bb_net = sec_bb / mcap

    vals = fc.valuation_multiples(stmts["income"], stmts["balance"],
                                  stmts["cashflow"], mcap, info=info)

    row = {
        "symbol": sym,
        "name": info["name"] or name,
        "sector": info["sector"] or sector,
        "industry": info["industry"],
        "price": price,
        "mktcap": mcap,

        # analyst
        "target": analyst["target"], "target_high": analyst["target_high"],
        "target_low": analyst["target_low"], "target_median": analyst["target_median"],
        "num_analysts": info["num_analysts"], "upside": analyst["upside"],

        # revisions
        "rev_net_30d": revisions["rev_net_30d"], "eps_drift": revisions["eps_drift"],

        # momentum / technicals
        "mom_12_1": ind.momentum_12_1(close),
        "ret_6m": ind.pct_return(close, 126),
        "ytd_return": _ytd_return(close),
        "realized_vol": ind.realized_vol(close),
        "max_dd_6m": ind.max_drawdown(close, 126),
        "dist_from_high": ind.distance_from_high(close),
        "rsi": ind.rsi(close),
        "above_50dma": maflags["above_50dma"],
        "above_200dma": maflags["above_200dma"],
        "golden_cross": maflags["golden_cross"],

        # stage
        "stage": stage["stage"], "stage_label": stage["stage_label"],
        "stage_length_weeks": stage["stage_length_weeks"], "mrs": stage["mrs"],
        "stage_score": STAGE_SCORE.get(stage["stage"], 50),

        # quality
        "gross_profitability": fc.gross_profitability(stmts["income"], stmts["balance"]),
        "piotroski": fc.piotroski_fscore(stmts["income"], stmts["balance"], stmts["cashflow"]),
        "accruals": fc.accruals(stmts["income"], stmts["cashflow"], stmts["balance"]),

        # value
        "pe": vals["pe"], "ps": vals["ps"], "ev_ebitda": vals["ev_ebitda"],
        "p_ocf": vals["p_ocf"], "earnings_yield": vals["earnings_yield"],
        "fcf_yield": vals["fcf_yield"], "book_to_market": vals["book_to_market"],

        # capital return
        "buyback_yield_net": bb_net, "buyback_yield_gross": bb["buyback_yield_gross"],
        "net_issuance": fc.net_issuance(shares["shares_now"], shares["shares_year_ago"]),

        # income / dividends
        "div_yield": divs["div_yield"],
        "div_growth_years": fc.dividend_growth_years(divs["div_annual"]),
        "payout_ratio": info["payout_ratio"],

        # positioning
        "insider_net_ratio": insider["insider_net_ratio"],
        "inst_accumulation": NAN,   # populated only when ENABLE_13F (see institutional.py)
    }
    return row


def build_factor_frame(universe: pd.DataFrame, log=print) -> pd.DataFrame:
    if fetch.yf is None:
        raise RuntimeError("yfinance not installed. `pip install yfinance edgartools pandas lxml`")

    from .universe import ticker_to_cik
    log("Loading ticker→CIK map from SEC…")
    cik_map = ticker_to_cik()

    log(f"Fetching benchmark prices ({fetch and 'SPY'})…")
    from config import BENCHMARK
    bench = fetch.fetch_prices(fetch.ticker(BENCHMARK))
    index_close = bench["Close"].dropna() if not bench.empty else pd.Series(dtype="float64")

    inst = None
    if ENABLE_13F:
        try:
            from .institutional import institutional_accumulation
            log("Building 13F institutional accumulation (slow)…")
            inst = institutional_accumulation(universe["symbol"].tolist(), cik_map)
        except Exception as e:
            log(f"  13F step skipped: {e}")

    rows, n = [], len(universe)
    for i, rec in enumerate(universe.itertuples(index=False), start=1):
        sym = rec.symbol
        try:
            row = compute_one(sym, getattr(rec, "name", sym),
                              getattr(rec, "sector", None), index_close, cik_map)
            if row:
                if inst is not None and sym in inst:
                    row["inst_accumulation"] = inst[sym]
                rows.append(row)
                status = f"conv-ready (stage {row['stage']}, upside {row['upside']})"
            else:
                status = "skipped (insufficient data)"
        except Exception as e:
            status = f"error: {e}"
        log(f"[{i}/{n}] {sym}: {status}")
        sys.stdout.flush()

    df = pd.DataFrame(rows)
    log(f"Built factor frame: {len(df)} stocks × {df.shape[1] if not df.empty else 0} columns")
    return df
