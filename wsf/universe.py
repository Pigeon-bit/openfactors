"""
Build the stock universe and the ticker -> SEC CIK map.

Default universe is the current S&P 500 (Wikipedia, with a GitHub CSV fallback).
Set WSF_UNIVERSE=custom and list symbols in universe.txt to use your own.
"""
from __future__ import annotations

import pandas as pd

from config import UNIVERSE, UNIVERSE_FILE, LIMIT, SEC_USER_AGENT
from .netutil import get_json

WIKI_SP500 = "https://en.wikipedia.org/wiki/List_of_S%26P_500_companies"
GITHUB_SP500 = ("https://raw.githubusercontent.com/datasets/"
                "s-and-p-500-companies/main/data/constituents.csv")
SEC_TICKERS = "https://www.sec.gov/files/company_tickers.json"


def _norm(sym: str) -> str:
    """Yahoo uses dashes where Wikipedia uses dots (BRK.B -> BRK-B)."""
    return str(sym).strip().upper().replace(".", "-")


def get_sp500() -> pd.DataFrame:
    """Return DataFrame with columns: symbol, name, sector."""
    # Primary: Wikipedia
    try:
        tables = pd.read_html(WIKI_SP500)
        df = tables[0]
        df = df.rename(columns={"Symbol": "symbol", "Security": "name",
                                "GICS Sector": "sector"})
        out = df[["symbol", "name", "sector"]].copy()
        out["symbol"] = out["symbol"].map(_norm)
        return out.dropna(subset=["symbol"]).reset_index(drop=True)
    except Exception:
        pass
    # Fallback: maintained GitHub CSV
    df = pd.read_csv(GITHUB_SP500)
    df = df.rename(columns={"Symbol": "symbol", "Security": "name",
                            "GICS Sector": "sector", "Name": "name", "Sector": "sector"})
    out = df[["symbol", "name", "sector"]].copy()
    out["symbol"] = out["symbol"].map(_norm)
    return out.dropna(subset=["symbol"]).reset_index(drop=True)


def get_custom() -> pd.DataFrame:
    syms = []
    if UNIVERSE_FILE.exists():
        for line in UNIVERSE_FILE.read_text().splitlines():
            line = line.strip()
            if line and not line.startswith("#"):
                syms.append(_norm(line.split(",")[0]))
    return pd.DataFrame({"symbol": syms, "name": syms, "sector": [None] * len(syms)})


def get_universe() -> pd.DataFrame:
    df = get_custom() if UNIVERSE == "custom" else get_sp500()
    df = df.drop_duplicates(subset=["symbol"]).reset_index(drop=True)
    if LIMIT:
        df = df.head(LIMIT).copy()
    return df


def ticker_to_cik() -> dict:
    """Map TICKER -> zero-padded 10-digit CIK (for SEC data.sec.gov calls)."""
    data = get_json(SEC_TICKERS,
                    headers={"User-Agent": SEC_USER_AGENT})
    if not data:
        return {}
    out = {}
    for row in data.values():
        out[_norm(row["ticker"])] = str(row["cik_str"]).zfill(10)
    return out
