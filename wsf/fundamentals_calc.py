"""
Fundamental metric calculations from financial-statement DataFrames.

Input statements use the yfinance orientation: line items are the row index and
period-end dates are the columns, most-recent first (column 0 == latest year).
Every function degrades gracefully -- a missing line item yields NaN/None rather
than an exception, because Yahoo/SEC data is patchy in the real world.

See METHODOLOGY.md for the exact definitions and citations (Piotroski 2000,
Novy-Marx 2013, Sloan 1996, Pontiff-Woodgate 2008, Faber shareholder yield).
"""
from __future__ import annotations

import math
import numpy as np
import pandas as pd

NAN = float("nan")


def g(df: pd.DataFrame | None, label: str, col: int = 0) -> float:
    """Safe scalar lookup: statement value for ``label`` at column ``col``."""
    if df is None or not isinstance(df, pd.DataFrame) or df.empty:
        return NAN
    if label not in df.index or df.shape[1] <= col:
        return NAN
    try:
        v = df.loc[label].iloc[col]
        v = float(v)
        return v if not math.isnan(v) else NAN
    except (KeyError, IndexError, TypeError, ValueError):
        return NAN


def first_present(df, labels, col=0):
    """Return the first non-NaN value across a list of synonymous labels."""
    for lab in labels:
        v = g(df, lab, col)
        if not math.isnan(v):
            return v
    return NAN


# --------------------------------------------------------------------------- #
# Quality
# --------------------------------------------------------------------------- #
def gross_profitability(income, balance) -> float:
    """Novy-Marx gross profitability = (Revenue - COGS) / Total Assets."""
    rev = first_present(income, ["Total Revenue", "Revenue", "Operating Revenue"])
    gp = g(income, "Gross Profit")
    if math.isnan(gp):
        cogs = first_present(income, ["Cost Of Revenue", "Cost Of Goods Sold"])
        gp = rev - cogs if not (math.isnan(rev) or math.isnan(cogs)) else NAN
    ta = g(balance, "Total Assets")
    if math.isnan(gp) or math.isnan(ta) or ta == 0:
        return NAN
    return gp / ta


def accruals(income, cashflow, balance) -> float:
    """Sloan accruals = (Net Income - Operating Cash Flow) / Total Assets.

    Lower (more negative) is better -- earnings backed by cash. Scoring negates.
    """
    ni = first_present(income, ["Net Income", "Net Income Common Stockholders"])
    ocf = first_present(cashflow, ["Operating Cash Flow", "Total Cash From Operating Activities"])
    ta = g(balance, "Total Assets")
    if any(math.isnan(x) for x in (ni, ocf, ta)) or ta == 0:
        return NAN
    return (ni - ocf) / ta


def piotroski_fscore(income, balance, cashflow) -> float:
    """Piotroski F-Score (0-9). Needs two consecutive annual periods.

    Returns NaN if there isn't enough history to compute the year-over-year
    comparisons. Uses beginning-of-year assets for ROA/turnover per the paper.
    """
    if any(d is None or d.empty or d.shape[1] < 2 for d in (income, balance)):
        return NAN

    ni0 = first_present(income, ["Net Income", "Net Income Common Stockholders"], 0)
    ni1 = first_present(income, ["Net Income", "Net Income Common Stockholders"], 1)
    ta0 = g(balance, "Total Assets", 0)
    ta1 = g(balance, "Total Assets", 1)
    ta2 = g(balance, "Total Assets", 2)
    ocf0 = first_present(cashflow, ["Operating Cash Flow", "Total Cash From Operating Activities"], 0)

    if any(math.isnan(x) or x == 0 for x in (ta0, ta1)):
        return NAN
    # beginning-of-year asset base; fall back to same-year if t-2 missing
    ta1_base = ta2 if not math.isnan(ta2) and ta2 != 0 else ta1

    score = 0
    checks = 0

    def add(cond):
        nonlocal score, checks
        if cond is None:
            return
        checks += 1
        score += 1 if cond else 0

    roa0 = ni0 / ta1 if not math.isnan(ni0) else None
    roa1 = ni1 / ta1_base if not math.isnan(ni1) else None
    add(None if roa0 is None else roa0 > 0)                       # 1 positive ROA
    add(None if math.isnan(ocf0) else ocf0 > 0)                  # 2 positive CFO
    add(None if (roa0 is None or roa1 is None) else roa0 > roa1)  # 3 rising ROA
    add(None if (math.isnan(ocf0) or math.isnan(ni0)) else ocf0 > ni0)  # 4 accruals

    ltd0 = first_present(balance, ["Long Term Debt", "Long Term Debt And Capital Lease Obligation"], 0)
    ltd1 = first_present(balance, ["Long Term Debt", "Long Term Debt And Capital Lease Obligation"], 1)
    if not (math.isnan(ltd0) or math.isnan(ltd1)):
        add((ltd0 / ta0) < (ltd1 / ta1))                          # 5 falling leverage
    else:
        add(None)

    ca0, cl0 = g(balance, "Current Assets", 0), g(balance, "Current Liabilities", 0)
    ca1, cl1 = g(balance, "Current Assets", 1), g(balance, "Current Liabilities", 1)
    if not any(math.isnan(x) or x == 0 for x in (cl0, cl1, ca0, ca1)):
        add((ca0 / cl0) > (ca1 / cl1))                            # 6 rising current ratio
    else:
        add(None)

    sh0 = first_present(balance, ["Share Issued", "Ordinary Shares Number", "Common Stock"], 0)
    sh1 = first_present(balance, ["Share Issued", "Ordinary Shares Number", "Common Stock"], 1)
    if not (math.isnan(sh0) or math.isnan(sh1)):
        add(sh0 <= sh1 * 1.001)                                   # 7 no new dilution
    else:
        add(None)

    rev0 = first_present(income, ["Total Revenue", "Revenue"], 0)
    rev1 = first_present(income, ["Total Revenue", "Revenue"], 1)
    gp0, gp1 = g(income, "Gross Profit", 0), g(income, "Gross Profit", 1)
    if not any(math.isnan(x) or x == 0 for x in (rev0, rev1, gp0, gp1)):
        add((gp0 / rev0) > (gp1 / rev1))                          # 8 rising margin
    else:
        add(None)

    if not any(math.isnan(x) or x == 0 for x in (rev0, rev1)):
        add((rev0 / ta1) > (rev1 / ta1_base))                     # 9 rising turnover
    else:
        add(None)

    if checks < 5:        # too little data to be meaningful
        return NAN
    # scale partial scores up to the 0-9 range so thin filers aren't penalized
    return round(score * 9.0 / checks, 1)


# --------------------------------------------------------------------------- #
# Valuation
# --------------------------------------------------------------------------- #
def valuation_multiples(income, balance, cashflow, market_cap, info=None) -> dict:
    info = info or {}
    rev = first_present(income, ["Total Revenue", "Revenue"])
    ni = first_present(income, ["Net Income", "Net Income Common Stockholders"])
    ebitda = first_present(income, ["EBITDA", "Normalized EBITDA"])
    ocf = first_present(cashflow, ["Operating Cash Flow", "Total Cash From Operating Activities"])
    fcf = first_present(cashflow, ["Free Cash Flow"])
    if math.isnan(fcf):
        capex = first_present(cashflow, ["Capital Expenditure"])
        fcf = ocf + capex if not (math.isnan(ocf) or math.isnan(capex)) else NAN  # capex is negative
    debt = first_present(balance, ["Total Debt", "Total Debt And Capital Lease Obligation"])
    cash = first_present(balance, ["Cash And Cash Equivalents", "Cash Cash Equivalents And Short Term Investments"])
    equity = first_present(balance, ["Common Stock Equity", "Stockholders Equity", "Total Equity Gross Minority Interest"])

    mc = market_cap if market_cap and market_cap > 0 else NAN
    ev = mc + (0 if math.isnan(debt) else debt) - (0 if math.isnan(cash) else cash) if not math.isnan(mc) else NAN

    def ratio(n, d):
        return float(n / d) if (not math.isnan(n) and not math.isnan(d) and d != 0) else NAN

    pe = ratio(mc, ni)
    ps = ratio(mc, rev)
    ev_ebitda = ratio(ev, ebitda)
    p_ocf = ratio(mc, ocf)
    earnings_yield = ratio(ni, mc)
    fcf_yield = ratio(fcf, mc)
    book_to_market = ratio(equity, mc)

    # prefer info-provided forward PE earnings yield if statement NI is messy
    if math.isnan(earnings_yield) and info.get("forwardPE"):
        try:
            earnings_yield = 1.0 / float(info["forwardPE"]) if float(info["forwardPE"]) > 0 else NAN
        except (TypeError, ValueError, ZeroDivisionError):
            pass

    return {"pe": pe, "ps": ps, "ev_ebitda": ev_ebitda, "p_ocf": p_ocf,
            "earnings_yield": earnings_yield, "fcf_yield": fcf_yield,
            "book_to_market": book_to_market}


# --------------------------------------------------------------------------- #
# Capital return
# --------------------------------------------------------------------------- #
def buyback_yield(cashflow, market_cap) -> dict:
    """Gross & net buyback yield from the cash-flow statement (latest year).

    Repurchase rows are negative (cash out); issuance is positive. Net nets them.
    """
    repurchase = first_present(cashflow, ["Repurchase Of Capital Stock",
                                          "Repurchase Of Common Stock",
                                          "Payments For Repurchase Of Common Stock"])
    issuance = first_present(cashflow, ["Issuance Of Capital Stock",
                                        "Issuance Of Common Stock",
                                        "Proceeds From Issuance Of Common Stock"])
    if not market_cap or market_cap <= 0:
        return {"buyback_yield_gross": NAN, "buyback_yield_net": NAN}
    gross = abs(repurchase) / market_cap if not math.isnan(repurchase) else NAN
    if not math.isnan(repurchase):
        net_cash = abs(repurchase) - (0 if math.isnan(issuance) else max(issuance, 0))
        net = net_cash / market_cap
    else:
        net = NAN
    return {"buyback_yield_gross": gross, "buyback_yield_net": net}


def net_issuance(shares_now: float, shares_year_ago: float) -> float:
    """Signed share-count change over ~1y. Negative = net buyback (good)."""
    if not shares_now or not shares_year_ago or shares_year_ago == 0:
        return NAN
    if any(math.isnan(x) for x in (shares_now, shares_year_ago)):
        return NAN
    return shares_now / shares_year_ago - 1.0


def dividend_growth_years(annual_dividends: pd.Series) -> int:
    """Count of trailing consecutive years with year-over-year dividend growth."""
    s = pd.Series(annual_dividends, dtype="float64").dropna()
    if len(s) < 2:
        return 0
    yrs = s.groupby(s.index.year).sum() if isinstance(s.index, pd.DatetimeIndex) else s
    yrs = yrs[yrs > 0]
    streak = 0
    vals = list(yrs.values)
    for i in range(len(vals) - 1, 0, -1):
        if vals[i] > vals[i - 1]:
            streak += 1
        else:
            break
    return streak


def dividend_yield(annual_dividends_per_share: float, price: float) -> float:
    if not price or price <= 0 or annual_dividends_per_share is None:
        return NAN
    if math.isnan(annual_dividends_per_share):
        return NAN
    return annual_dividends_per_share / price
