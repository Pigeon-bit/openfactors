"""
End-to-end pipeline: universe -> factors -> scores -> lenses -> stocks.json.

Run from the project root:
    python run.py                 # full S&P 500 (live)
    WSF_LIMIT=25 python run.py    # quick 25-stock smoke test
"""
from __future__ import annotations

import time
from datetime import datetime

from config import LOG_DIR, STOCKS_JSON
from . import scoring, lenses as lens_mod, output
from .factors import build_factor_frame
from .universe import get_universe


def _make_logger():
    logfile = LOG_DIR / f"run_{datetime.now():%Y%m%d_%H%M%S}.log"
    fh = open(logfile, "a")

    def log(msg):
        line = f"{datetime.now():%H:%M:%S}  {msg}"
        print(line)
        fh.write(line + "\n")
        fh.flush()
    return log, logfile


def run() -> dict:
    log, logfile = _make_logger()
    t0 = time.time()
    log("=" * 64)
    log("WSF-Rankings pipeline starting")

    universe = get_universe()
    log(f"Universe: {len(universe)} symbols")

    df = build_factor_frame(universe, log=log)
    if df.empty:
        log("No data fetched — aborting. (Check network access to Yahoo/SEC.)")
        return {}

    log("Scoring factors…")
    scored = scoring.score(df)

    log("Building lenses…")
    lenses = lens_mod.build_lenses(scored)

    log("Writing outputs…")
    payload = output.write_outputs(scored, lenses)

    dt = time.time() - t0
    log(f"Done in {dt:.0f}s → {STOCKS_JSON}")
    _print_summary(scored, log)
    log(f"Log: {logfile}")
    return payload


def _print_summary(df, log):
    log("-" * 64)
    log("Top 10 by Conviction 2.0:")
    cols = ["rank", "symbol", "conviction", "wsf_score", "stage_label", "upside"]
    have = [c for c in cols if c in df.columns]
    for _, r in df.head(10).iterrows():
        log("   " + "  ".join(f"{c}={r[c]}" for c in have))


if __name__ == "__main__":
    run()
