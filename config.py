"""
Central configuration for the WSF-Rankings pipeline.

Everything tunable lives here: the stock universe, factor weights, lens rules,
thresholds, paths, and network etiquette settings. Edit this file rather than
hunting through the modules.
"""
from __future__ import annotations

import os
from pathlib import Path

# --------------------------------------------------------------------------- #
# Paths
# --------------------------------------------------------------------------- #
ROOT = Path(__file__).resolve().parent
DATA_DIR = ROOT / "data"          # generated outputs (stocks.json, csv, ...)
CACHE_DIR = ROOT / ".cache"       # on-disk caches of raw fetches
LOG_DIR = ROOT / "logs"
for _d in (DATA_DIR, CACHE_DIR, LOG_DIR):
    _d.mkdir(exist_ok=True)

STOCKS_JSON = DATA_DIR / "stocks.json"   # primary output, viewer reads this
STOCKS_CSV = DATA_DIR / "stocks.csv"

# --------------------------------------------------------------------------- #
# Universe
# --------------------------------------------------------------------------- #
# "sp500"  -> current S&P 500 constituents (default)
# "custom" -> read tickers from UNIVERSE_FILE (one symbol per line)
UNIVERSE = os.environ.get("WSF_UNIVERSE", "sp500")
UNIVERSE_FILE = ROOT / "universe.txt"
BENCHMARK = "SPY"                 # used for Mansfield relative strength

# Limit the universe while testing (None = all). e.g. WSF_LIMIT=25
LIMIT = int(os.environ["WSF_LIMIT"]) if os.environ.get("WSF_LIMIT") else None

# --------------------------------------------------------------------------- #
# Network etiquette
# --------------------------------------------------------------------------- #
# A *descriptive* User-Agent is REQUIRED by SEC (name + email). Edit this.
SEC_USER_AGENT = os.environ.get("WSF_SEC_UA", "WSF-Rankings research you@example.com")
SEC_MAX_RPS = 8                  # SEC hard limit is 10 req/s/IP; stay under it
YAHOO_MAX_RPS = 2                # Yahoo is unofficial & rate-limits aggressively
HTTP_TIMEOUT = 20
HTTP_RETRIES = 5
CACHE_TTL_SECONDS = 60 * 60 * 20  # 20h: fresh each trading day, reused intraday

# 13F institutional ingestion is accurate but slow (hundreds of large filings).
# Off by default; turn on with WSF_ENABLE_13F=1 once you're happy with the rest.
ENABLE_13F = os.environ.get("WSF_ENABLE_13F", "0") == "1"

# --------------------------------------------------------------------------- #
# FAITHFUL REPLICA of a paid stock-ranking site's published "Conviction" score.
# Their stated formula: 40% analyst upside + 35% stage analysis + 25% buyback.
# We reproduce it so you can compare ours against theirs head-to-head.
# --------------------------------------------------------------------------- #
WSF_REPLICA_WEIGHTS = {
    "analyst_upside": 0.40,
    "stage": 0.35,
    "buyback_yield": 0.25,
}

# --------------------------------------------------------------------------- #
# IMPROVED factor model ("Conviction 2.0").
#
# Rationale (see METHODOLOGY.md for citations): the academic evidence behind
# each sleeve, in descending strength, is estimate revisions, momentum,
# quality/profitability, net issuance, and low-volatility. Raw analyst
# price-target upside is weakly/biasedly predictive (Green-Hand-Sikochi 2022),
# so it is demoted from 40% to 2%. Weights sum to 1.0.
# --------------------------------------------------------------------------- #
FACTOR_WEIGHTS = {
    "revisions": 0.25,      # analyst EPS estimate-revision breadth + drift (Zacks engine)
    "momentum": 0.20,       # 12-1 price momentum (Jegadeesh-Titman)
    "quality": 0.20,        # gross profitability + Piotroski F + low accruals
    "value": 0.12,          # earnings yield + book/market + FCF yield
    "net_issuance": 0.10,   # signed share-count change (net buybacks; Pontiff-Woodgate)
    "low_vol": 0.07,        # inverse realized volatility (Frazzini-Pedersen)
    "positioning": 0.04,    # insider buying + institutional accumulation
    "analyst_upside": 0.02, # demoted: small undervaluation tilt only
}

# Sub-weights inside the composite "quality" and "value" sleeves.
QUALITY_SUBWEIGHTS = {"gross_profitability": 0.45, "piotroski": 0.35, "neg_accruals": 0.20}
VALUE_SUBWEIGHTS = {"earnings_yield": 0.40, "book_to_market": 0.30, "fcf_yield": 0.30}

# Factors that load on sectors and should be ranked WITHIN sector (neutralized).
SECTOR_NEUTRAL_FACTORS = {"value", "quality"}

# Winsorization percentiles and z-score cap for the scoring pipeline.
WINSOR_LIMITS = (0.01, 0.99)
Z_CAP = 3.0

# --------------------------------------------------------------------------- #
# Stage analysis (Stan Weinstein) tunables.
# --------------------------------------------------------------------------- #
STAGE_MA_WEEKS = 30              # 30-week SMA (canonical Weinstein)
STAGE_SLOPE_LOOKBACK = 5        # weeks used to measure MA slope
STAGE_SLOPE_BAND = 0.005        # +/-0.5% => "rising"/"falling", else "flat"
STAGE_MRS_LOOKBACK = 52         # weeks for Mansfield relative-strength average
STAGE_MIN_DWELL = 2             # weeks a condition must persist to switch stage

# Map a stage to a 0-100 sub-score used by the replica conviction blend.
STAGE_SCORE = {2: 100, 1: 60, 3: 35, 4: 0, 0: 50}

# --------------------------------------------------------------------------- #
# Lens definitions. Each lens is (display name, emoji, selector key).
# Selection logic lives in wsf/lenses.py; thresholds are here.
# --------------------------------------------------------------------------- #
LENS_TOP_N = 50                 # how many names each ranked lens shows
STEADY_CLIMBER_MIN_6M_RETURN = 0.0      # positive 6-month return
STEADY_CLIMBER_MAX_DRAWDOWN = 0.15      # no >15% drawdown from high
DIVIDEND_MIN_YEARS_GROWTH = 3           # consecutive years of dividend growth
DIVIDEND_MAX_PAYOUT = 0.80              # sustainable payout ratio ceiling
BUYBACK_MIN_YIELD = 0.01                # >=1% trailing buyback yield to qualify

SCHEMA_VERSION = "2.0"
