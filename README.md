# OpenFactors 🔍

> *Working name — rename to whatever you launch under.*

A **free, transparent, open-source stock-ranking tool** — and an honest experiment. It rebuilds the kind of daily stock-ranking engine that paid sites charge ~$200/year for, using **only free public data** (Yahoo Finance + SEC EDGAR), then **backtests whether the method actually beats the market.**

## See it in action

![The dashboard: 11 lenses, every stock scored 0–100](assets/dashboard.png)
*The dashboard: 11 lenses, every stock scored 0–100*

![Per-stock breakdown: see exactly why it scored](assets/stock-breakdown.png)
*Per-stock breakdown: see exactly why it scored*

![Survivorship-bias-free backtest vs. the S&P 500](data/backtest.png)
*Survivorship-bias-free backtest vs. the S&P 500*

The short answer, stated up front because most tools in this space won't: **it doesn't reliably beat just buying an index fund.** And that honesty is the whole point.

> ⚠️ **Not investment advice.** This is an educational, open-source research tool. It organizes public data into transparent scores. It does not predict prices, recommend trades, or know your financial situation. See the disclaimer at the bottom.

---

## The honest result first

A survivorship-bias-free backtest (S&P 500, 2010→2026, monthly rebalance, top-quintile, net of costs):

| Strategy | CAGR | Sharpe | Max Drawdown |
|---|---:|---:|---:|
| **SPY (just buy the index)** | **14.5%** | **1.01** | −23.9% |
| Trend factor | 14.0% | 0.98 | −21.5% |
| Equal-weight benchmark | 13.6% | 0.90 | −27.0% |
| Our blended "Price Composite" | 12.9% | 0.95 | −19.5% |

The factor model trails the index on return *and* risk-adjusted return. Its only edge is a slightly shallower drawdown. An earlier version showed a fake "+3.6% edge" — that turned out to be **survivorship bias**, and fixing it erased the edge. That correction is the most important thing in this repo.

So why publish a tool that doesn't beat the market? Because **a transparent, honest "no" is more useful than a hyped "yes,"** and the tool is still a genuinely good way to *organize research and learn how factor investing actually works*.

---

## What it does

- Screens the **S&P 500 daily** and scores every stock **0–100** on a transparent, **published** formula (no black box — the weights live in `config.py`).
- Sorts them into **11 "lenses"** (Highest Upside, Steady Climbers, Top Conviction, Dividend Growth, Stage Analysis, Aggressive Buybacks, plus evidence-based additions: Revision Leaders, Quality Compounders, Deep Value, Low-Volatility Leaders, Smart-Money).
- Ships a **single-file local dashboard** to browse the rankings and see *why* each stock scored the way it did.
- Includes a **survivorship-bias-free backtester** so you can check the method honestly instead of trusting a cherry-picked chart.

It blends signals with real academic support — estimate revisions, momentum, quality (Piotroski/gross profitability), value, net buybacks, low-volatility — and deliberately **down-weights analyst price targets**, which the research shows are weak predictors (the thing the paid sites lean on hardest).

## Quickstart

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt

python scripts/make_sample.py     # demo data, then open viewer/index.html
python run.py                     # live S&P 500 rankings (set WSF_SEC_UA to "Your Name email")
python run_backtest.py            # the honest, survivorship-bias-free backtest
```

## How it works & how it was tested

- **[METHODOLOGY.md](METHODOLOGY.md)** — every factor, formula, and weight, with citations.
- **[BACKTEST.md](BACKTEST.md)** — what's honestly testable on free data, and the survivorship-bias story in detail.

## Data sources (all free, no API key)

Yahoo Finance (`yfinance`) for prices/analyst data/fundamentals; SEC EDGAR for filings, buybacks, and historical index membership. No subscriptions, no keys, nothing leaves your machine.

## Limitations (read these)

- Rankings are **relative**, not predictions. Past patterns ≠ future returns.
- Free fundamentals are shallow; delisted-company prices are gappy. Some factors (notably analyst estimate *revisions*) can't be backtested rigorously on free data.
- An in-sample backtest is the **weakest** form of evidence. Treat results as sanity checks, not proof.
- This will not make you rich, and anyone who tells you their stock-ranker will is selling something.

## License

MIT — see [LICENSE](LICENSE). Free to use, fork, and learn from.

---

### Disclaimer

OpenFactors is for educational and informational purposes only and is **not investment, financial, legal, or tax advice**. Nothing here is a recommendation to buy or sell any security. Markets involve risk, including loss of principal. The author is not a licensed financial advisor. Do your own research and consult a qualified professional before making investment decisions.
