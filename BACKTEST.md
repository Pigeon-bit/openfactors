# Backtest

Does ranking stocks this way actually beat just buying the index? This module is the honest attempt to answer that — and, just as importantly, to be clear about what free data *cannot* answer.

## TL;DR

```bash
python scripts/backtest_synthetic.py    # offline self-test (no network) → data/backtest_sample.html
python run_backtest.py                  # live S&P 500 backtest → data/backtest.html  (run in Claude Code / your terminal)
open data/backtest.html
```

It runs a monthly-rebalanced, long-only, top-quintile strategy for each price factor and an equal-weight composite, net of transaction costs, and compares them to the equal-weight universe and SPY. Outputs an equity-curve chart, a metrics table (CAGR, volatility, Sharpe, max drawdown, excess return, hit rate, turnover), an HTML report, and a returns CSV.

**It now runs survivorship-bias-free by default.** `run_backtest.py` reconstructs which stocks were *actually* in the S&P 500 on each historical date (free, from Wikipedia's current list + change log) and only holds index members as of each rebalance — so it no longer secretly backtests today's winners. Set `WSF_BT_SURVIVORSHIP=0` to see the old biased mode for comparison; the gap between the two is the bias.

## What it honestly tests — and what it can't

A real backtest may only use information available *on each historical date*. That single rule decides what's testable for free:

- **Testable (full price history is free):** momentum (12-1), low-volatility, trend (price vs ~200-day MA), and distance-from-high — plus their equal-weight composite. These are the price-based part of Conviction 2.0.
- **NOT testable on free data:** analyst price-target upside and — the big one — **EPS estimate revisions**. Free sources (yfinance) only give *current* snapshots, not historical ones. Those two sleeves are Conviction 2.0's largest weights (27% combined), so this backtest validates the price engine, **not** the full live score.
- **Partially testable (not yet wired):** quality, value, and net-issuance can be replayed point-in-time from SEC XBRL using each filing's `filed` date. The hooks exist (`wsf/fetch.sec_*`) but historical fundamental ingestion isn't built into the backtest yet — it's the natural next extension.

So: a strong price-composite result here is encouraging and means the trend/momentum machinery works; it is **not** proof the full Conviction 2.0 score outperforms. Treat it as testing the foundation, not the whole building.

## Reading the results

- **Excess CAGR / Hit Rate** are measured against the equal-weight universe (a fairer bar than cap-weighted SPY for an equal-weight strategy).
- **Sharpe** uses a 0% risk-free rate, annualized from monthly returns.
- **Avg Turnover** is one-way; multiply by your real round-trip cost to sanity-check the cost drag.
- The synthetic self-test (`backtest_synthetic.py`) injects a known momentum-persistence effect; the composite is *expected* to beat the benchmark there — that's how we verify the engine computes selections, returns, and costs correctly. Its absolute numbers are not realistic (synthetic stocks lack a common market factor, so benchmark volatility is unrealistically low). The **live** run is the one with real-world meaning.

## Important caveats

- **Survivorship bias — now corrected by default, with one residual gap.** The backtest reconstructs point-in-time index membership, so it only holds names that were genuinely in the S&P 500 on each date. The remaining gap: companies that later *delisted* (bankruptcy, buyout) often have no price history on free Yahoo data, so they silently drop out — a smaller, opposite-direction bias. Closing it completely needs delisted-price history from a paid source (Sharadar/Norgate). The offline test `tests/test_membership.py` demonstrates the correction working (the biased run earns ~2x the point-in-time run on rigged data).
- **Delisting / data-artifact guards.** Free price panels of delisted names are messy (abrupt endings, sub-$1 dead quotes, reused ticker symbols, bad splits), which can manufacture phantom returns. The engine drops sub-$1 prices, only forms a return between two *consecutive valid* month-end prices, and caps implausible monthly returns (>200%) — so a few bad tickers can't corrupt the benchmark or momentum sleeve. A name simply leaves the book when its clean data ends; no explicit delisting return is modeled (a minor, ~neutral simplification). `tests/test_backtest_clean.py` verifies this (it turns a 141,000% phantom benchmark vol back into ~4%).
- **Factor decay.** Published edges weaken after publication; an in-sample backtest is the *weakest* form of evidence. Validea's publicly tracked Piotroski model has underperformed for years — a cautionary real-world example.
- **Costs & frictions are simplified.** Flat bps on turnover; no slippage, taxes, borrow, or capacity limits.
- **Not investment advice.** This measures historical model behavior on public data. The past is not the future.

## Knobs

```bash
WSF_BT_START=2008-01-01  WSF_BT_QUANTILE=0.1  WSF_BT_COST=15  python run_backtest.py
```

`WSF_BT_START` history start · `WSF_BT_QUANTILE` top fraction held (0.1 = top decile) · `WSF_BT_COST` bps per side · `WSF_BT_SURVIVORSHIP=0` disable point-in-time membership (biased mode, for comparison) · `WSF_LIMIT` cap universe for a fast test.
