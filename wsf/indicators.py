"""
Pure technical indicators computed from a daily adjusted-close price series.

No network, no side effects -> fully unit-testable. Every function tolerates
short/NaN series by returning ``float('nan')`` rather than raising, so a single
thin stock never crashes a universe-wide run.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

TRADING_DAYS_YEAR = 252
TRADING_DAYS_MONTH = 21


def _clean(close: pd.Series) -> pd.Series:
    return pd.Series(close, dtype="float64").dropna()


def sma(close: pd.Series, window: int) -> float:
    s = _clean(close)
    if len(s) < window:
        return float("nan")
    return float(s.iloc[-window:].mean())


def pct_return(close: pd.Series, days: int) -> float:
    """Simple return over the last ``days`` trading days."""
    s = _clean(close)
    if len(s) <= days:
        return float("nan")
    return float(s.iloc[-1] / s.iloc[-days - 1] - 1.0)


def momentum_12_1(close: pd.Series) -> float:
    """Academic 12-1 momentum: 11-month return skipping the most recent month.

    mom = P[t-21] / P[t-252] - 1   (Jegadeesh & Titman 1993; skip-month avoids
    short-term reversal). Returns NaN if <~12 months of history.
    """
    s = _clean(close)
    if len(s) <= TRADING_DAYS_YEAR:
        return float("nan")
    p_recent = s.iloc[-TRADING_DAYS_MONTH - 1]      # ~1 month ago
    p_year = s.iloc[-TRADING_DAYS_YEAR - 1]         # ~12 months ago
    if p_year <= 0:
        return float("nan")
    return float(p_recent / p_year - 1.0)


def realized_vol(close: pd.Series, window: int = TRADING_DAYS_YEAR) -> float:
    """Annualized realized volatility of daily log-ish returns."""
    s = _clean(close)
    if len(s) < window + 1:
        window = len(s) - 1
    if window < 20:
        return float("nan")
    rets = s.pct_change().dropna().iloc[-window:]
    return float(rets.std(ddof=1) * np.sqrt(TRADING_DAYS_YEAR))


def max_drawdown(close: pd.Series, lookback: int = TRADING_DAYS_YEAR // 2) -> float:
    """Worst peak-to-trough decline over the trailing window (a negative number).

    e.g. -0.22 means the stock fell 22% from its running high at some point.
    """
    s = _clean(close)
    if len(s) < 2:
        return float("nan")
    s = s.iloc[-lookback:]
    running_max = s.cummax()
    drawdown = s / running_max - 1.0
    return float(drawdown.min())


def distance_from_high(close: pd.Series, lookback: int = TRADING_DAYS_YEAR) -> float:
    """How far below the trailing high the latest price sits (negative or 0)."""
    s = _clean(close)
    if s.empty:
        return float("nan")
    window = s.iloc[-lookback:]
    return float(s.iloc[-1] / window.max() - 1.0)


def moving_average_flags(close: pd.Series) -> dict:
    """50/200-day MA position + golden/death-cross state."""
    s = _clean(close)
    out = {"dma50": float("nan"), "dma200": float("nan"),
           "above_50dma": None, "above_200dma": None,
           "golden_cross": None, "death_cross": None}
    if len(s) < 50:
        return out
    ma50 = s.rolling(50).mean()
    out["dma50"] = float(ma50.iloc[-1])
    out["above_50dma"] = bool(s.iloc[-1] > ma50.iloc[-1])
    if len(s) >= 200:
        ma200 = s.rolling(200).mean()
        out["dma200"] = float(ma200.iloc[-1])
        out["above_200dma"] = bool(s.iloc[-1] > ma200.iloc[-1])
        # cross within the last ~10 sessions
        cross = (ma50 - ma200)
        recent = cross.iloc[-10:]
        out["golden_cross"] = bool((recent.iloc[0] < 0) and (recent.iloc[-1] > 0))
        out["death_cross"] = bool((recent.iloc[0] > 0) and (recent.iloc[-1] < 0))
    return out


def rsi(close: pd.Series, window: int = 14) -> float:
    s = _clean(close)
    if len(s) < window + 1:
        return float("nan")
    delta = s.diff()
    gain = delta.clip(lower=0).rolling(window).mean()
    loss = (-delta.clip(upper=0)).rolling(window).mean()
    rs = gain / loss.replace(0, np.nan)
    val = 100 - 100 / (1 + rs)
    return float(val.iloc[-1])
