"""
Cross-sectional factor scoring.

Recipe (the index-provider standard -- MSCI/S&P):
    raw -> winsorize -> cross-sectional z-score -> cap at +/-3 -> fill missing
        -> (optional) sector-neutralize -> weight & sum -> percentile to 0-100

Two scores are produced for every stock:
  * conviction  -- our improved, evidence-weighted composite (0-100)
  * wsf_score   -- a faithful replica of a paid stock-ranking site's published
                   40% upside / 35% stage / 25% buyback formula (0-100)

Missing factor values become z=0 (the universe mean), i.e. a neutral tilt, so a
stock is never rewarded or punished for absent data.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from config import (FACTOR_WEIGHTS, QUALITY_SUBWEIGHTS, VALUE_SUBWEIGHTS,
                    SECTOR_NEUTRAL_FACTORS, WINSOR_LIMITS, Z_CAP,
                    WSF_REPLICA_WEIGHTS)


# --------------------------------------------------------------------------- #
# Primitives
# --------------------------------------------------------------------------- #
def winsorize(s: pd.Series, limits=WINSOR_LIMITS) -> pd.Series:
    lo, hi = s.quantile(limits[0]), s.quantile(limits[1])
    return s.clip(lo, hi)


def cs_z(s: pd.Series, cap: float = Z_CAP) -> pd.Series:
    """Cross-sectional z-score with winsorization and a +/- cap."""
    s = pd.to_numeric(s, errors="coerce")
    if s.notna().sum() < 3:
        return pd.Series(0.0, index=s.index)
    x = winsorize(s)
    std = x.std(ddof=0)
    if std == 0 or np.isnan(std):
        return pd.Series(0.0, index=s.index)
    return ((x - x.mean()) / std).clip(-cap, cap)


def sector_z(s: pd.Series, sectors: pd.Series, cap: float = Z_CAP) -> pd.Series:
    """Z-score *within* each sector (neutralizes sector tilts)."""
    s = pd.to_numeric(s, errors="coerce")
    def _z(v):
        if v.notna().sum() < 3 or v.std(ddof=0) in (0, np.nan):
            return pd.Series(0.0, index=v.index)
        return ((v - v.mean()) / v.std(ddof=0))
    out = s.groupby(sectors).transform(_z)
    return out.clip(-cap, cap)


def pct_rank(s: pd.Series) -> pd.Series:
    """Percentile rank -> 0..100 (higher value = higher percentile)."""
    return s.rank(pct=True) * 100.0


def _z(df, col, sector_neutral=False):
    if col not in df.columns:
        return pd.Series(0.0, index=df.index)
    if sector_neutral and "sector" in df.columns:
        z = sector_z(df[col], df["sector"])
    else:
        z = cs_z(df[col])
    return z.fillna(0.0)


# --------------------------------------------------------------------------- #
# Sleeve construction
# --------------------------------------------------------------------------- #
def build_sleeves(df: pd.DataFrame) -> pd.DataFrame:
    """Compute each factor sleeve as a z-score column ``<name>_z``."""
    out = df.copy()

    # Revisions: net 30d revision ratio + EPS estimate drift
    rev = (_z(out, "rev_net_30d") * 0.6) + (_z(out, "eps_drift") * 0.4)
    out["revisions_z"] = cs_z(rev).fillna(0.0)

    # Momentum: 12-1 price momentum
    out["momentum_z"] = _z(out, "mom_12_1")

    # Quality: gross profitability + Piotroski + (negative) accruals; sector-neutral
    q = (_z(out, "gross_profitability") * QUALITY_SUBWEIGHTS["gross_profitability"]
         + _z(out, "piotroski") * QUALITY_SUBWEIGHTS["piotroski"]
         + (-_z(out, "accruals")) * QUALITY_SUBWEIGHTS["neg_accruals"])
    out["quality_raw"] = q
    out["quality_z"] = (sector_z(q, out["sector"]) if "sector" in out else cs_z(q)).fillna(0.0)

    # Value: earnings yield + book/market + FCF yield; sector-neutral
    v = (_z(out, "earnings_yield") * VALUE_SUBWEIGHTS["earnings_yield"]
         + _z(out, "book_to_market") * VALUE_SUBWEIGHTS["book_to_market"]
         + _z(out, "fcf_yield") * VALUE_SUBWEIGHTS["fcf_yield"])
    out["value_raw"] = v
    out["value_z"] = (sector_z(v, out["sector"]) if "sector" in out else cs_z(v)).fillna(0.0)

    # Net issuance: negative share-count change is good -> invert sign
    out["net_issuance_z"] = (-_z(out, "net_issuance")).fillna(0.0)

    # Low volatility: lower realized vol is better -> invert sign
    out["low_vol_z"] = (-_z(out, "realized_vol")).fillna(0.0)

    # Positioning: insider buying + institutional accumulation
    pos = (_z(out, "insider_net_ratio") * 0.5) + (_z(out, "inst_accumulation") * 0.5)
    out["positioning_z"] = cs_z(pos).fillna(0.0)

    # Analyst upside: demoted, small tilt only
    out["analyst_upside_z"] = _z(out, "upside")

    return out


# --------------------------------------------------------------------------- #
# Composite scores
# --------------------------------------------------------------------------- #
def score(df: pd.DataFrame) -> pd.DataFrame:
    out = build_sleeves(df)

    # ---- Improved composite (Conviction 2.0) ----
    composite = pd.Series(0.0, index=out.index)
    for factor, w in FACTOR_WEIGHTS.items():
        composite = composite + w * out[f"{factor}_z"]
    out["composite_z"] = composite
    out["conviction"] = pct_rank(composite).round(0)

    # Per-sleeve 0-100 sub-scores for the UI breakdown
    for factor in FACTOR_WEIGHTS:
        out[f"{factor}_score"] = pct_rank(out[f"{factor}_z"]).round(0)

    # ---- Faithful WSF replica: 40% upside / 35% stage / 25% buyback ----
    # Missing component -> neutral 50th percentile so the blend never goes NaN.
    up = (pct_rank(out["upside"]) if "upside" in out else pd.Series(50.0, index=out.index)).fillna(50.0)
    st = (pct_rank(out["stage_score"]) if "stage_score" in out else pd.Series(50.0, index=out.index)).fillna(50.0)
    bb = (pct_rank(out["buyback_yield_net"]) if "buyback_yield_net" in out else pd.Series(50.0, index=out.index)).fillna(50.0)
    out["wsf_upside_score"] = up.round(0)
    out["wsf_stage_score"] = st.round(0)
    out["wsf_buyback_score"] = bb.round(0)
    out["wsf_score"] = (WSF_REPLICA_WEIGHTS["analyst_upside"] * up
                        + WSF_REPLICA_WEIGHTS["stage"] * st
                        + WSF_REPLICA_WEIGHTS["buyback_yield"] * bb).round(0)

    # Ranks
    out["rank"] = out["conviction"].rank(ascending=False, method="first").astype(int)
    out["wsf_rank"] = out["wsf_score"].rank(ascending=False, method="first").astype(int)
    return out.sort_values("conviction", ascending=False).reset_index(drop=True)
