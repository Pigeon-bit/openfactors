"""
Lenses = curated views over the scored universe.

The first six reproduce a paid stock-ranking site's lenses; the last five are new,
each tied to a signal with strong published evidence (see METHODOLOGY.md).
A lens is just a filter + sort + a chosen display metric -- the heavy lifting
already happened in scoring.py.
"""
from __future__ import annotations

import math
import pandas as pd

from config import (LENS_TOP_N, STEADY_CLIMBER_MIN_6M_RETURN,
                    STEADY_CLIMBER_MAX_DRAWDOWN, DIVIDEND_MIN_YEARS_GROWTH,
                    DIVIDEND_MAX_PAYOUT, BUYBACK_MIN_YIELD)


def _rows(df: pd.DataFrame, metric_col: str, metric_label: str, n=LENS_TOP_N):
    """Serialize the top ``n`` rows of an already-sorted frame for output."""
    out = []
    for i, (_, r) in enumerate(df.head(n).iterrows(), start=1):
        val = r.get(metric_col)
        out.append({
            "pos": i,
            "symbol": r.get("symbol"),
            "name": r.get("name"),
            "sector": r.get("sector"),
            "conviction": _num(r.get("conviction")),
            "metric_label": metric_label,
            "metric_value": _num(val),
            "price": _num(r.get("price")),
            "upside": _num(r.get("upside")),
            "stage_label": r.get("stage_label"),
        })
    return out


def _num(v):
    try:
        f = float(v)
        return None if math.isnan(f) else round(f, 4)
    except (TypeError, ValueError):
        return None


def build_lenses(df: pd.DataFrame) -> dict:
    lenses = {}

    # ---------------- Original six ----------------
    # 1. Highest Upside
    d = df.dropna(subset=["upside"]).sort_values("upside", ascending=False)
    lenses["highest_upside"] = {
        "name": "Highest Upside", "emoji": "📈",
        "blurb": "Largest gap between price and analyst price target.",
        "rows": _rows(d, "upside", "Wall St Upside")}

    # 2. Steady Climbers: positive 6m return, shallow drawdown, still has upside
    d = df[(df["ret_6m"] > STEADY_CLIMBER_MIN_6M_RETURN)
           & (df["max_dd_6m"] > -STEADY_CLIMBER_MAX_DRAWDOWN)
           & (df["upside"] > 0)].sort_values("conviction", ascending=False)
    lenses["steady_climbers"] = {
        "name": "Steady Climbers", "emoji": "🧗",
        "blurb": f"Positive 6-month return, no >{int(STEADY_CLIMBER_MAX_DRAWDOWN*100)}% drawdown, upside remaining.",
        "rows": _rows(d, "ret_6m", "6-Month Return")}

    # 3. Top Conviction (our improved composite)
    d = df.sort_values("conviction", ascending=False)
    lenses["top_conviction"] = {
        "name": "Top Conviction", "emoji": "🎯",
        "blurb": "Highest overall Conviction 2.0 score across all factors.",
        "rows": _rows(d, "conviction", "Conviction")}

    # 4. Dividend Growth
    d = df[(df["div_growth_years"] >= DIVIDEND_MIN_YEARS_GROWTH)
           & (df["payout_ratio"].fillna(1.0) <= DIVIDEND_MAX_PAYOUT)
           & (df["upside"] > 0)].sort_values("div_growth_years", ascending=False)
    lenses["dividend_growth"] = {
        "name": "Dividend Growth", "emoji": "💰",
        "blurb": f"{DIVIDEND_MIN_YEARS_GROWTH}+ years of dividend growth, sustainable payout, upside remaining.",
        "rows": _rows(d, "div_yield", "Dividend Yield")}

    # 5. Stage Analysis (Weinstein Stage 2 advancing)
    d = df[df["stage"] == 2].sort_values("mom_12_1", ascending=False)
    lenses["stage_analysis"] = {
        "name": "Stage Analysis", "emoji": "📊",
        "blurb": "Weinstein Stage 2 (Advancing): above a rising 30-week MA with positive relative strength.",
        "rows": _rows(d, "mom_12_1", "12-1 Momentum")}

    # 6. Aggressive Buybacks
    d = df[df["buyback_yield_net"] >= BUYBACK_MIN_YIELD].sort_values("buyback_yield_net", ascending=False)
    lenses["aggressive_buybacks"] = {
        "name": "Aggressive Buybacks", "emoji": "🔄",
        "blurb": "Largest net share repurchases as a % of market cap.",
        "rows": _rows(d, "buyback_yield_net", "Net Buyback Yield")}

    # ---------------- New, evidence-based lenses ----------------
    # 7. Estimate Revision Leaders (the Zacks engine)
    d = df.dropna(subset=["rev_net_30d"]).sort_values("revisions_score", ascending=False)
    lenses["revision_leaders"] = {
        "name": "Revision Leaders", "emoji": "⬆️",
        "blurb": "Analysts are raising EPS estimates fastest — the strongest near-term signal in the research.",
        "rows": _rows(d, "rev_net_30d", "Net 30d Revisions")}

    # 8. Quality Compounders (high gross profitability + F-score, with momentum)
    d = df[(df["quality_z"] > 0.5) & (df["mom_12_1"] > 0)].sort_values("quality_score", ascending=False)
    lenses["quality_compounders"] = {
        "name": "Quality Compounders", "emoji": "💎",
        "blurb": "High gross profitability and Piotroski F-score with an intact uptrend — quality that's working.",
        "rows": _rows(d, "piotroski", "Piotroski F")}

    # 9. Deep Value, trap-screened (cheap AND not low-quality)
    d = df[(df["value_z"] > 0.5) & (df["quality_z"] > 0)].sort_values("value_score", ascending=False)
    lenses["deep_value"] = {
        "name": "Deep Value", "emoji": "🏷️",
        "blurb": "Cheapest names on a sector-neutral basis, filtered to avoid value traps (quality above median).",
        "rows": _rows(d, "earnings_yield", "Earnings Yield")}

    # 10. Low-Volatility Leaders (defensive, still advancing)
    d = df[(df["low_vol_z"] > 0.5) & (df["mom_12_1"] > 0)].sort_values("low_vol_score", ascending=False)
    lenses["low_volatility"] = {
        "name": "Low-Volatility Leaders", "emoji": "🛡️",
        "blurb": "Lowest realized volatility with positive momentum — strong risk-adjusted candidates.",
        "rows": _rows(d, "realized_vol", "Realized Vol")}

    # 11. Smart-Money Conviction (insider + institutional)
    d = df.sort_values("positioning_score", ascending=False)
    lenses["smart_money"] = {
        "name": "Smart-Money Conviction", "emoji": "🏛️",
        "blurb": "Net insider buying and institutional accumulation — where the people closest to the company are adding.",
        "rows": _rows(d, "insider_net_ratio", "Insider Net Buy Ratio")}

    return lenses
