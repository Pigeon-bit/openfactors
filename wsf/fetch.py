"""
Data fetchers built on yfinance (no key) + SEC EDGAR (no key).

Each function is defensive: Yahoo returns empty frames and missing keys all the
time, so everything is wrapped to return NaN/None instead of raising. Attribute
names follow the verified yfinance 1.4.x API (see METHODOLOGY.md sources).
"""
from __future__ import annotations

import math
from datetime import datetime, timedelta

import numpy as np
import pandas as pd

try:
    import yfinance as yf
except ImportError:  # allows import of pure-logic modules without yfinance present
    yf = None

from config import YAHOO_MAX_RPS
from .netutil import RateLimiter, sec_get_json

NAN = float("nan")
yahoo_limiter = RateLimiter(YAHOO_MAX_RPS)


def ticker(sym: str):
    yahoo_limiter.wait()
    return yf.Ticker(sym)


# --------------------------------------------------------------------------- #
# Prices
# --------------------------------------------------------------------------- #
def fetch_prices(t, period="2y") -> pd.DataFrame:
    """Daily adjusted OHLCV. Returns empty DataFrame on failure."""
    try:
        df = t.history(period=period, interval="1d", auto_adjust=True)
        return df if isinstance(df, pd.DataFrame) else pd.DataFrame()
    except Exception:
        return pd.DataFrame()


# --------------------------------------------------------------------------- #
# Identity / size
# --------------------------------------------------------------------------- #
def fetch_info(t) -> dict:
    out = {"sector": None, "industry": None, "market_cap": NAN, "price": NAN,
           "shares": NAN, "payout_ratio": NAN, "beta": NAN, "name": None,
           "num_analysts": NAN, "forwardPE": NAN}
    fi = {}
    try:
        fi = dict(t.fast_info)
    except Exception:
        fi = {}
    out["price"] = _f(fi.get("last_price"))
    out["market_cap"] = _f(fi.get("market_cap"))
    out["shares"] = _f(fi.get("shares"))
    try:
        info = t.info or {}
    except Exception:
        info = {}
    out["sector"] = info.get("sector")
    out["industry"] = info.get("industry")
    out["name"] = info.get("longName") or info.get("shortName")
    out["payout_ratio"] = _f(info.get("payoutRatio"))
    out["beta"] = _f(info.get("beta"))
    out["num_analysts"] = _f(info.get("numberOfAnalystOpinions"))
    out["forwardPE"] = _f(info.get("forwardPE"))
    if math.isnan(out["price"]):
        out["price"] = _f(info.get("currentPrice") or info.get("regularMarketPrice"))
    if math.isnan(out["market_cap"]):
        out["market_cap"] = _f(info.get("marketCap"))
    return out


# --------------------------------------------------------------------------- #
# Analyst targets
# --------------------------------------------------------------------------- #
def fetch_analyst(t, price: float) -> dict:
    out = {"target": NAN, "target_high": NAN, "target_low": NAN,
           "target_median": NAN, "upside": NAN}
    try:
        pt = t.analyst_price_targets or {}
    except Exception:
        pt = {}
    out["target"] = _f(pt.get("mean"))
    out["target_high"] = _f(pt.get("high"))
    out["target_low"] = _f(pt.get("low"))
    out["target_median"] = _f(pt.get("median"))
    cur = _f(pt.get("current"))
    base = price if (price and not math.isnan(price)) else cur
    if not math.isnan(out["target"]) and base and not math.isnan(base) and base > 0:
        out["upside"] = out["target"] / base - 1.0
    return out


# --------------------------------------------------------------------------- #
# Estimate revisions
# --------------------------------------------------------------------------- #
def fetch_revisions(t, num_analysts: float) -> dict:
    out = {"rev_net_30d": NAN, "eps_drift": NAN}
    try:
        rev = t.eps_revisions
        if isinstance(rev, pd.DataFrame) and not rev.empty:
            row = rev.loc["0y"] if "0y" in rev.index else rev.iloc[min(2, len(rev) - 1)]
            up = _f(row.get("upLast30days"))
            dn = _f(row.get("downLast30days"))
            denom = num_analysts if (num_analysts and not math.isnan(num_analysts) and num_analysts > 0) else 10.0
            if not (math.isnan(up) or math.isnan(dn)):
                out["rev_net_30d"] = (up - dn) / denom
    except Exception:
        pass
    try:
        tr = t.eps_trend
        if isinstance(tr, pd.DataFrame) and not tr.empty:
            row = tr.loc["0y"] if "0y" in tr.index else tr.iloc[min(2, len(tr) - 1)]
            cur = _f(row.get("current"))
            ago = _f(row.get("90daysAgo"))
            if not (math.isnan(cur) or math.isnan(ago)) and abs(ago) > 0:
                out["eps_drift"] = (cur - ago) / abs(ago)
    except Exception:
        pass
    return out


# --------------------------------------------------------------------------- #
# Insider activity
# --------------------------------------------------------------------------- #
def fetch_insider(t) -> dict:
    """Net insider buy ratio over ~6 months, range [-1, 1]."""
    out = {"insider_net_ratio": NAN}
    try:
        tx = t.insider_transactions
        if isinstance(tx, pd.DataFrame) and not tx.empty:
            df = tx.copy()
            date_col = "Start Date" if "Start Date" in df.columns else None
            if date_col:
                df[date_col] = pd.to_datetime(df[date_col], errors="coerce")
                cutoff = pd.Timestamp(datetime.now() - timedelta(days=180))
                df = df[df[date_col] >= cutoff]
            if not df.empty and "Transaction" in df.columns and "Shares" in df.columns:
                txt = df["Transaction"].astype(str).str.lower()
                buys = df.loc[txt.str.contains("purchase|buy"), "Shares"].abs().sum()
                sells = df.loc[txt.str.contains("sale|sell"), "Shares"].abs().sum()
                tot = buys + sells
                if tot > 0:
                    out["insider_net_ratio"] = float((buys - sells) / tot)
    except Exception:
        pass
    return out


# --------------------------------------------------------------------------- #
# Share count (net issuance)
# --------------------------------------------------------------------------- #
def fetch_shares_change(t) -> dict:
    out = {"shares_now": NAN, "shares_year_ago": NAN}
    try:
        s = t.get_shares_full(start=(datetime.now() - timedelta(days=420)).strftime("%Y-%m-%d"))
        if s is not None and len(s):
            s = pd.Series(s).dropna()
            s.index = pd.to_datetime(s.index)
            s = s.sort_index()
            out["shares_now"] = float(s.iloc[-1])
            cutoff = s.index[-1] - pd.Timedelta(days=365)
            prior = s[s.index <= cutoff]
            out["shares_year_ago"] = float(prior.iloc[-1]) if len(prior) else float(s.iloc[0])
    except Exception:
        pass
    return out


# --------------------------------------------------------------------------- #
# Dividends
# --------------------------------------------------------------------------- #
def fetch_dividends(t, price: float) -> dict:
    out = {"div_annual": pd.Series(dtype="float64"), "div_yield": NAN, "div_ttm": NAN}
    try:
        d = t.dividends
        if d is not None and len(d):
            d = pd.Series(d).dropna()
            d.index = pd.to_datetime(d.index)
            out["div_annual"] = d
            ttm = d[d.index >= (d.index[-1] - pd.Timedelta(days=365))].sum()
            out["div_ttm"] = float(ttm)
            if price and not math.isnan(price) and price > 0:
                out["div_yield"] = float(ttm) / price
    except Exception:
        pass
    return out


# --------------------------------------------------------------------------- #
# Statements
# --------------------------------------------------------------------------- #
def fetch_statements(t) -> dict:
    def safe(attr):
        try:
            df = getattr(t, attr)
            return df if isinstance(df, pd.DataFrame) else pd.DataFrame()
        except Exception:
            return pd.DataFrame()
    return {"income": safe("income_stmt"),
            "balance": safe("balance_sheet"),
            "cashflow": safe("cash_flow")}


# --------------------------------------------------------------------------- #
# SEC buyback cross-check
# --------------------------------------------------------------------------- #
def sec_buyback_latest(cik: str) -> float:
    """Latest annual buyback dollars from SEC XBRL (positive number) or NaN."""
    if not cik:
        return NAN
    for tag in ("PaymentsForRepurchaseOfCommonStock", "PaymentsForRepurchaseOfEquity"):
        url = (f"https://data.sec.gov/api/xbrl/companyconcept/"
               f"CIK{cik}/us-gaap/{tag}.json")
        data = sec_get_json(url)
        if not data:
            continue
        try:
            rows = data["units"]["USD"]
            annual = [r for r in rows if r.get("form") == "10-K" and "start" in r and "end" in r]
            annual = [r for r in annual
                      if (pd.to_datetime(r["end"]) - pd.to_datetime(r["start"])).days > 300]
            if annual:
                annual.sort(key=lambda r: r["end"])
                return float(abs(annual[-1]["val"]))
        except (KeyError, TypeError, ValueError):
            continue
    return NAN


def _f(v):
    try:
        if v is None:
            return NAN
        f = float(v)
        return f if not math.isnan(f) else NAN
    except (TypeError, ValueError):
        return NAN
