# Methodology

How OpenFactors scores stocks, why it differs from the paid model it's based on, and the evidence behind every choice.

---

## 1. What the paid model does

The approach this is modeled on is, underneath, simple: a nightly batch job ranks the S&P 500 and serves the results; the subscription mostly pays for a polished interface and convenience. The published scoring formula is **40% analyst price-target upside + 35% Weinstein stage analysis + 25% buyback yield**, presented across six "lenses."

The key realization: every input that formula needs is **free public data** — analyst targets, prices, buybacks, and SEC filings. None of it is proprietary. So the ranking can be rebuilt from scratch for $0 — and, more usefully, the weak parts can be fixed and the whole thing can be honestly backtested (which is what the rest of this document does).

---

## 2. Two scores

### 2a. Paid-model replica (faithful)
We reproduce the paid formula exactly so you can compare head-to-head. Each component is converted to a 0–100 cross-sectional percentile, then:

```
wsf_score = 0.40 · pct(analyst_upside) + 0.35 · pct(stage_score) + 0.25 · pct(buyback_yield_net)
```

where `stage_score` maps Weinstein stages to {Stage 2: 100, Stage 1: 60, Stage 3: 35, Stage 4: 0}.

### 2b. Conviction 2.0 (improved)
The single biggest weakness in the paid model is the 40% on raw analyst price-target upside. The research is clear that implied upside is optimistically biased and only weakly predictive — it works a little on *claimed undervaluation* and essentially not at all elsewhere (Green, Hand & Sikochi 2022; Brav & Lehavy 2003). The signal that formula is *reaching for* — "where are expectations heading" — is far better captured by **analyst estimate revisions**, the engine behind the Zacks Rank.

So Conviction 2.0 reweights toward the signals with strong, replicated, multi-market evidence:

| Sleeve | Weight | Rationale (see §6 refs) |
|---|---:|---|
| Estimate revisions | 25% | Strongest near-term predictor; post-revision/earnings drift (Chan-Jegadeesh-Lakonishok 1996) |
| Momentum (12-1) | 20% | Robust and replicated (Jegadeesh-Titman 1993); diversifies value |
| Quality | 20% | Gross profitability ≈ as strong as value (Novy-Marx 2013); Piotroski guards value traps |
| Value | 12% | Real premium, best blended; sector-neutralized |
| Net buybacks | 10% | Net issuance among the most robust characteristics (Pontiff-Woodgate 2008) |
| Low volatility | 7% | Better risk-adjusted returns (Frazzini-Pedersen 2014) |
| Positioning | 4% | Insider + institutional, à la TipRanks; noisy, small weight |
| Analyst upside | 2% | Demoted from 40%; small undervaluation tilt only |

Weights sum to 1.0 and live in `config.FACTOR_WEIGHTS` — edit freely.

---

## 3. Exact signal definitions

**Estimate revisions.** `rev_net_30d = (upLast30days − downLast30days) / num_analysts` from `Ticker.eps_revisions` (FY1/"0y" row), blended 60/40 with `eps_drift = (current − 90daysAgo)/|90daysAgo|` from `Ticker.eps_trend`. Denominator uses `|·|` so signs stay correct for negative EPS.

**Momentum (12-1).** `mom = P[t−21] / P[t−252] − 1` — the 11-month return skipping the most recent month to avoid short-term reversal (Jegadeesh-Titman; Asness-Moskowitz-Pedersen 2013).

**Weinstein stage analysis.** Weekly close vs. its 30-week SMA, classified by a **state machine** (Stage 1 and Stage 3 are identical in isolation — both flat-MA bases — and are disambiguated only by the prior regime). Inputs: MA slope over 5 weeks with a ±0.5% dead-band, price-vs-MA persistence, and **Mansfield relative strength** `MRS = (RP / SMA(RP,52) − 1)·100`, `RP = (stock/index)·100`. A 2-week minimum dwell suppresses whipsaw. (`wsf/stage_analysis.py`.)

**Quality.** Three sub-factors, z-scored and blended 45/35/20:
- *Gross profitability* = (Revenue − COGS) / Total Assets (Novy-Marx 2013).
- *Piotroski F-score* (0–9): nine binary checks across profitability, leverage/liquidity, and efficiency, using beginning-of-year assets for ROA/turnover (Piotroski 2000). Partial scores are scaled up when a thin filer is missing inputs.
- *Accruals* = (Net Income − Operating Cash Flow) / Total Assets; lower is better, so the sign is inverted (Sloan 1996).
The quality sleeve is **sector-neutralized**.

**Value.** Earnings yield + book-to-market + FCF yield (z-scored, blended 40/30/30), **sector-neutralized**. Cheap *and* low-quality is screened out of the Deep Value lens to avoid traps.

**Net buybacks / issuance.** `net_issuance = shares[t]/shares[t−1y] − 1` (negative = net repurchase = good; inverted in scoring). Cash buyback yield is also computed from the cash-flow statement and cross-checked against SEC XBRL `PaymentsForRepurchaseOfCommonStock`.

**Low volatility.** Annualized realized vol of daily returns over 252 days; inverted (Frazzini-Pedersen 2014).

**Positioning.** Insider net-buy ratio `(buys − sells)/(buys + sells)` over ~6 months from `Ticker.insider_transactions`, blended with optional 13F institutional accumulation (count of tracked "smart-money" funds adding vs. trimming; `WSF_ENABLE_13F=1`).

**Analyst upside.** `mean_target / price − 1` from `Ticker.analyst_price_targets`. Kept, but tiny weight.

---

## 4. Scoring recipe

The index-provider standard (MSCI/S&P), applied cross-sectionally each run:

```
raw factor
  → winsorize at 1st/99th percentile
  → z-score  z = (x − mean)/std,  capped at ±3
  → (value & quality only) re-z within GICS sector  [neutralize]
  → fill missing with z = 0  (neutral; never rewards/penalizes absent data)
  → weighted sum across sleeves → composite z
  → percentile rank × 100 → Conviction (0–100)
```

Per-sleeve 0–100 sub-scores are also emitted so the dashboard can show the full breakdown (transparency is the whole point — the incumbents hide their weights; ours are published in `config.py`).

---

## 5. The eleven lenses

Original six: **Highest Upside** (analyst upside), **Steady Climbers** (positive 6-mo return, <15% drawdown, upside remaining), **Top Conviction** (full composite), **Dividend Growth** (3+ yrs growth, payout ≤ 80%, upside), **Stage Analysis** (Weinstein Stage 2), **Aggressive Buybacks** (net buyback yield ≥ 1%).

New five: **Revision Leaders** (top estimate-revision sleeve), **Quality Compounders** (high quality + positive momentum), **Deep Value** (cheap, sector-neutral, quality-above-median to dodge traps), **Low-Volatility Leaders** (low vol + positive momentum), **Smart-Money Conviction** (insider + institutional positioning).

---

## 6. Data sources & reliability

- **yfinance** (Yahoo, unofficial): prices, `analyst_price_targets` (dict), `eps_revisions`/`eps_trend`, `insider_transactions`, `get_shares_full`, `dividends`, `income_stmt`/`balance_sheet`/`cash_flow`, `fast_info`/`info`. Cached to disk; rate-limited; every field wrapped so missing data returns NaN. Yahoo statements are shallow and occasionally mislabeled — treat as prototyping-grade.
- **SEC EDGAR** (official, no key, descriptive User-Agent required, ≤10 req/s): `company_tickers.json` (ticker→CIK), XBRL `companyfacts`/`companyconcept` for buybacks, 13F via `edgartools`. Source of truth for fundamentals.

---

## 7. Limitations & honest caveats

- **Rankings, not predictions.** Scores are relative within the S&P 500 on a given day.
- **Factor decay is real.** Validea's *publicly tracked* Piotroski model has underperformed for years — a published edge is not a guarantee. Backtest with transaction costs and out-of-sample data before trusting any weighting.
- **Look-ahead discipline.** Flow metrics use trailing-twelve-month data; for a rigorous backtest you'd need point-in-time fundamentals (SEC XBRL `filed` dates), which this pipeline reads but does not yet snapshot historically.
- **Not investment advice.** This organizes public data into a transparent score. It does not know your goals, and it is not a recommendation to buy or sell anything.

---

## 8. References

Green, Hand & Sikochi (2022), *The Information Content of Sell-Side Analysts' Price Targets* · Brav & Lehavy (2003), target-price informativeness · Jegadeesh & Titman (1993), momentum · Asness, Moskowitz & Pedersen (2013), *Value and Momentum Everywhere* · Chan, Jegadeesh & Lakonishok (1996), momentum & estimate revisions · Novy-Marx (2013), gross profitability · Piotroski (2000), F-score · Sloan (1996), accruals · Pontiff & Woodgate (2008), share issuance · Frazzini & Pedersen (2014), *Betting Against Beta* · Weinstein (1988), *Secrets for Profiting in Bull and Bear Markets* · Zacks Rank methodology · MSCI / S&P factor-index methodologies (z-scoring & winsorization). Full URLs are in the research notes that accompanied this build.
