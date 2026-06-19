"""
Stan Weinstein Stage Analysis as a deterministic state machine.

Key insight from the source material: Stage 1 (basing after a decline) and
Stage 3 (topping after an advance) look *identical* on a single bar -- both are
flat-MA ranges. They can only be told apart by what came before. So a per-bar
classifier is impossible; we carry state across the series.

Stages
  1  Basing      price chops around a flattening MA, after a downtrend
  2  Advancing   price persistently above a rising 30-week MA, RS positive
  3  Topping     price chops around a flattening MA, after an uptrend
  4  Declining   price persistently below a falling 30-week MA

References: Weinstein, *Secrets for Profiting in Bull and Bear Markets* (1988);
Mansfield relative strength; see METHODOLOGY.md.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from config import (STAGE_MA_WEEKS, STAGE_SLOPE_LOOKBACK, STAGE_SLOPE_BAND,
                    STAGE_MRS_LOOKBACK, STAGE_MIN_DWELL)

STAGE_LABELS = {0: "Unknown", 1: "Basing", 2: "Advancing", 3: "Topping", 4: "Declining"}


def to_weekly(daily_close: pd.Series) -> pd.Series:
    """Resample a daily close series to weekly (Friday-anchored) last price."""
    s = pd.Series(daily_close, dtype="float64").dropna()
    if s.empty:
        return s
    if not isinstance(s.index, pd.DatetimeIndex):
        s.index = pd.to_datetime(s.index)
    return s.resample("W-FRI").last().dropna()


def mansfield_rs(stock_w: pd.Series, index_w: pd.Series,
                 lookback: int = STAGE_MRS_LOOKBACK) -> pd.Series:
    """Mansfield Relative Strength oscillator (zero-centered).

    RP  = (stock / index) * 100
    MRS = (RP / SMA(RP, n) - 1) * 100      ; sign is what matters (>0 outperforming)
    """
    df = pd.concat([stock_w, index_w], axis=1, keys=["s", "i"]).dropna()
    if df.empty:
        return pd.Series(dtype="float64")
    rp = (df["s"] / df["i"]) * 100.0
    rp_ma = rp.rolling(lookback, min_periods=max(4, lookback // 4)).mean()
    return (rp / rp_ma - 1.0) * 100.0


def classify_stages(daily_close: pd.Series, daily_index_close: pd.Series) -> dict:
    """Run the state machine and return the *current* stage + diagnostics.

    Returns a dict: stage (int 0-4), stage_label, stage_length_weeks,
    ma_slope (fractional), above_ma (bool), mrs (latest Mansfield RS),
    pct_above_ma (fraction of last 10 weeks closed above the MA).
    """
    out = {"stage": 0, "stage_label": "Unknown", "stage_length_weeks": 0,
           "ma_slope": float("nan"), "above_ma": None, "mrs": float("nan"),
           "pct_above_ma": float("nan")}

    w = to_weekly(daily_close)
    iw = to_weekly(daily_index_close)
    if len(w) < STAGE_MA_WEEKS + STAGE_SLOPE_LOOKBACK + 2:
        return out

    ma = w.rolling(STAGE_MA_WEEKS).mean()
    slope = (ma - ma.shift(STAGE_SLOPE_LOOKBACK)) / ma.shift(STAGE_SLOPE_LOOKBACK)
    above = w > ma
    frac_above = above.rolling(10).mean()
    mrs = mansfield_rs(w, iw)

    df = pd.concat([w, ma, slope, above, frac_above, mrs], axis=1)
    df.columns = ["close", "ma", "slope", "above", "frac_above", "mrs"]
    df = df.dropna(subset=["ma", "slope"])
    if df.empty:
        return out

    stage = 0
    dwell = 0           # how long the candidate condition has persisted
    candidate = 0
    stage_start_idx = 0
    stages_series = []

    for i, row in enumerate(df.itertuples(index=False)):
        rising = row.slope > STAGE_SLOPE_BAND
        falling = row.slope < -STAGE_SLOPE_BAND
        mrs_pos = (not np.isnan(row.mrs)) and row.mrs > 0
        mrs_neg = (not np.isnan(row.mrs)) and row.mrs < 0

        if row.above and rising and (mrs_pos or np.isnan(row.mrs)):
            cand = 2
        elif (not row.above) and falling and (mrs_neg or np.isnan(row.mrs)):
            cand = 4
        else:
            # flat / transitional base -> disambiguate by prior regime
            if stage in (2, 3):
                cand = 3
            elif stage in (4, 1):
                cand = 1
            else:
                cand = 1 if not row.above else 3

        if cand == candidate:
            dwell += 1
        else:
            candidate = cand
            dwell = 1

        # commit a stage change only after it persists STAGE_MIN_DWELL weeks
        if candidate != stage and dwell >= STAGE_MIN_DWELL:
            stage = candidate
            stage_start_idx = i
        elif stage == 0:
            stage = candidate           # cold start: accept immediately
            stage_start_idx = i
        stages_series.append(stage)

    last = df.iloc[-1]
    out.update({
        "stage": int(stage),
        "stage_label": STAGE_LABELS.get(int(stage), "Unknown"),
        "stage_length_weeks": int(len(df) - stage_start_idx),
        "ma_slope": float(last["slope"]),
        "above_ma": bool(last["above"]),
        "mrs": float(last["mrs"]) if not np.isnan(last["mrs"]) else float("nan"),
        "pct_above_ma": float(last["frac_above"]) if not np.isnan(last["frac_above"]) else float("nan"),
    })
    return out
