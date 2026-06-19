"""
Serialize the scored universe + lenses into stocks.json (+ a flat CSV).

The JSON schema mirrors what a paid stock-ranking site serves (a top-level object
with screened_at / results / sector_performance), extended with our richer
per-stock factor breakdown and the extra lenses. The local viewer reads it
directly.
"""
from __future__ import annotations

import json
import math
from datetime import datetime, timezone

import numpy as np
import pandas as pd

from config import STOCKS_JSON, STOCKS_CSV, SCHEMA_VERSION, FACTOR_WEIGHTS

# Columns surfaced per stock in the JSON (kept explicit for a stable schema).
RESULT_FIELDS = [
    "rank", "symbol", "name", "sector", "industry", "price", "mktcap",
    "conviction", "wsf_score", "wsf_rank",
    "target", "target_high", "target_low", "target_median", "num_analysts",
    "upside", "rev_net_30d", "eps_drift",
    "mom_12_1", "ret_6m", "ytd_return", "realized_vol", "max_dd_6m",
    "dist_from_high", "rsi", "above_50dma", "above_200dma", "golden_cross",
    "stage", "stage_label", "stage_length_weeks", "mrs",
    "gross_profitability", "piotroski", "accruals",
    "pe", "ps", "ev_ebitda", "p_ocf", "earnings_yield", "fcf_yield", "book_to_market",
    "buyback_yield_net", "buyback_yield_gross", "net_issuance",
    "div_yield", "div_growth_years", "payout_ratio",
    "insider_net_ratio", "inst_accumulation",
    # sleeve sub-scores (0-100) for the conviction breakdown
    "revisions_score", "momentum_score", "quality_score", "value_score",
    "net_issuance_score", "low_vol_score", "positioning_score", "analyst_upside_score",
    # replica sub-scores
    "wsf_upside_score", "wsf_stage_score", "wsf_buyback_score",
]


def _clean(v):
    """Make a value JSON-safe: NaN/inf -> None, numpy -> python scalar."""
    if isinstance(v, (np.integer,)):
        return int(v)
    if isinstance(v, (np.floating,)):
        v = float(v)
    if isinstance(v, float):
        return None if (math.isnan(v) or math.isinf(v)) else round(v, 4)
    if isinstance(v, (np.bool_,)):
        return bool(v)
    return v


def _records(df: pd.DataFrame) -> list:
    out = []
    for _, r in df.iterrows():
        rec = {}
        for f in RESULT_FIELDS:
            if f in df.columns:
                rec[f] = _clean(r.get(f))
        out.append(rec)
    return out


def sector_performance(df: pd.DataFrame) -> list:
    if "sector" not in df.columns or "ytd_return" not in df.columns:
        return []
    g = (df.dropna(subset=["sector"])
           .groupby("sector")["ytd_return"].mean()
           .sort_values(ascending=False))
    return [{"sector": s, "ytd_return": _clean(v)} for s, v in g.items()]


def build_output(df: pd.DataFrame, lenses: dict) -> dict:
    advancing = int((df["stage"] == 2).sum()) if "stage" in df else 0
    declining = int((df["stage"] == 4).sum()) if "stage" in df else 0
    avg_upside = _clean(df["upside"].mean()) if "upside" in df else None
    return {
        "schema_version": SCHEMA_VERSION,
        "screened_at": datetime.now(timezone.utc).isoformat(),
        "generator": "wsf-rankings (free, yfinance + SEC EDGAR)",
        "factor_weights": FACTOR_WEIGHTS,
        "meta": {
            "stocks_ranked": int(len(df)),
            "advancing_stage2": advancing,
            "declining_stage4": declining,
            "avg_upside": avg_upside,
        },
        "results": _records(df),
        "lenses": lenses,
        "sector_performance": sector_performance(df),
    }


def write_outputs(df: pd.DataFrame, lenses: dict) -> dict:
    payload = build_output(df, lenses)
    blob = json.dumps(payload, indent=2)
    STOCKS_JSON.write_text(blob)
    # stocks.js lets the viewer load by double-click (no local server / CORS).
    (STOCKS_JSON.parent / "stocks.js").write_text("window.STOCKS = " + blob + ";\n")
    cols = [c for c in RESULT_FIELDS if c in df.columns]
    df[cols].to_csv(STOCKS_CSV, index=False)
    return payload
