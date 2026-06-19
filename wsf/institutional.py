"""
OPTIONAL 13F institutional-accumulation signal (off by default; WSF_ENABLE_13F=1).

Rather than ingest all ~7,000 13F filers, we track a curated set of well-known
"smart money" managers and measure, per ticker, how many of them increased vs.
decreased their position quarter-over-quarter. That net count becomes the
``inst_accumulation`` raw factor (scoring z-scores it). Uses edgartools, whose
13F holdings frames expose a per-holding ``ticker`` column.

This is the one module that needs live validation on your machine (the build
sandbox can't reach SEC). It is wrapped defensively and degrades to {} on any
problem, so the rest of the pipeline is unaffected.
"""
from __future__ import annotations

from collections import defaultdict

# A starter set of notable 13F filers (name -> CIK). Edit freely.
NOTABLE_FUNDS = {
    "Berkshire Hathaway": 1067983,
    "Pershing Square": 1336528,
    "Scion (Burry)": 1649339,
    "Bridgewater": 1350694,
    "Renaissance Technologies": 1037389,
    "Tiger Global": 1167483,
    "Duquesne (Druckenmiller)": 1536411,
    "Appaloosa (Tepper)": 1656456,
    "Baupost (Klarman)": 1061768,
    "Lone Pine": 1061165,
    "Coatue": 1135730,
    "Viking Global": 1103804,
    "Third Point (Loeb)": 1040273,
    "Greenlight (Einhorn)": 1079114,
    "Akre Capital": 1112520,
}


def institutional_accumulation(symbols, cik_map=None) -> dict:
    """Return {ticker: net_count} where net_count = (#funds adding) - (#funds trimming).

    Only tickers in ``symbols`` are reported. Empty dict on failure.
    """
    try:
        from edgar import set_identity, Company
        from config import SEC_USER_AGENT
        set_identity(SEC_USER_AGENT)
    except Exception:
        return {}

    universe = set(symbols)
    net = defaultdict(int)
    any_data = False

    for name, cik in NOTABLE_FUNDS.items():
        try:
            filings = Company(cik).get_filings(form="13F-HR")
            objs = filings.latest(2)
            if objs is None:
                continue
            latest, prior = (objs[0], objs[1]) if isinstance(objs, (list, tuple)) else (objs, None)
            cur = _holdings_by_ticker(latest)
            prev = _holdings_by_ticker(prior) if prior is not None else {}
            if not cur:
                continue
            any_data = True
            for tk, shares in cur.items():
                if tk not in universe:
                    continue
                before = prev.get(tk, 0)
                if shares > before * 1.02:
                    net[tk] += 1
                elif shares < before * 0.98:
                    net[tk] -= 1
        except Exception:
            continue

    return dict(net) if any_data else {}


def _holdings_by_ticker(filing_obj) -> dict:
    """Aggregate a 13F filing's holdings into {ticker: total_shares}."""
    out = defaultdict(float)
    try:
        f13 = filing_obj.obj()
        hold = f13.holdings
        if hold is None or len(hold) == 0:
            return {}
        df = hold
        tcol = "ticker" if "ticker" in df.columns else None
        scol = next((c for c in ("shares", "Shares", "sshPrnamt") if c in df.columns), None)
        if tcol is None or scol is None:
            return {}
        for _, r in df.iterrows():
            tk = str(r[tcol]).strip().upper().replace(".", "-")
            if tk and tk != "NONE":
                try:
                    out[tk] += float(r[scol])
                except (TypeError, ValueError):
                    pass
    except Exception:
        return {}
    return dict(out)
