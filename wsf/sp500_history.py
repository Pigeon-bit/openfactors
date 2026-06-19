"""
Point-in-time S&P 500 membership — the survivorship-bias fix, for free.

Answers "who was in the S&P 500 on date X" so the backtest only holds names that
were actually in the index on each rebalance (instead of secretly holding today's
winners). Two free sources, tried in order by ``load_membership()``:

  1. GitHub fja05680/sp500 — a maintained CSV of full historical constituent
     *snapshots* (date -> complete member list). Purpose-built, point-in-time,
     complete. Primary.
  2. Wikipedia — current list + "selected changes" log, walked backwards.
     Fallback. (Requires a real User-Agent or Wikipedia returns 403 — the bug
     that made the first attempt silently fall back to biased mode.)

Both fetches send a browser-like User-Agent and are cached to disk. The class is
constructable from explicit data so the logic is unit-testable offline.
"""
from __future__ import annotations

import bisect
import io

import pandas as pd
import requests

from .netutil import cache_get, cache_put

WIKI = "https://en.wikipedia.org/wiki/List_of_S%26P_500_companies"
GH_API = "https://api.github.com/repos/fja05680/sp500/contents/"
_UA = {"User-Agent": "Mozilla/5.0 (compatible; WSF-Rankings/2.0; research)"}


def _norm(t) -> str:
    return str(t).strip().upper().replace(".", "-")


def _get_text(url: str, cache=True) -> str:
    if cache:
        hit = cache_get("TEXT::" + url)
        if hit is not None:
            return hit
    r = requests.get(url, headers=_UA, timeout=30)
    r.raise_for_status()
    if cache:
        cache_put("TEXT::" + url, r.text)
    return r.text


def _get_json(url: str):
    r = requests.get(url, headers=_UA, timeout=30)
    r.raise_for_status()
    return r.json()


class MembershipHistory:
    def __init__(self, current: set[str], changes: pd.DataFrame):
        """current = today's members; changes = DataFrame[date, added, removed]."""
        self.current = {_norm(t) for t in current if t and str(t) != "nan"}
        ch = changes.copy()
        ch["date"] = pd.to_datetime(ch["date"], errors="coerce")
        ch = ch.dropna(subset=["date"]).sort_values("date")
        self.changes = ch.reset_index(drop=True)
        self._snapshots = None          # set in snapshot mode
        self._snap_dates = None
        self.source = "explicit"

    # ---- queries (work in both snapshot and changes mode) ----------------- #
    def members_on(self, date) -> set[str]:
        """Set of tickers that were S&P 500 members as of ``date``."""
        d = pd.Timestamp(date)
        if self._snapshots:
            i = bisect.bisect_right(self._snap_dates, d) - 1
            i = max(i, 0)               # before first snapshot: use earliest
            return set(self._snapshots[i][1])
        members = set(self.current)     # changes mode: reverse changes after `date`
        for row in self.changes[self.changes["date"] > d].sort_values(
                "date", ascending=False).itertuples(index=False):
            a, r = getattr(row, "added", None), getattr(row, "removed", None)
            added = _norm(a) if (a is not None and pd.notna(a)) else None
            removed = _norm(r) if (r is not None and pd.notna(r)) else None
            if added and added not in ("NONE", "NAN", ""):
                members.discard(added)
            if removed and removed not in ("NONE", "NAN", ""):
                members.add(removed)
        return members

    def all_tickers(self, start, end=None) -> set[str]:
        """Union of every ticker that was a member at any month-end in the range."""
        end = pd.Timestamp(end) if end else pd.Timestamp.today()
        out = set()
        for m in pd.date_range(pd.Timestamp(start), end, freq="MS"):
            out |= self.members_on(m)
        out |= self.current
        return out

    def monthly_mask(self, monthly_index, columns) -> pd.DataFrame:
        """Bool DataFrame (months x tickers): True where ticker was a member."""
        cols = list(columns)
        data = [[c in self.members_on(d) for c in cols] for d in monthly_index]
        return pd.DataFrame(data, index=monthly_index, columns=cols)

    # ---- constructors ----------------------------------------------------- #
    @classmethod
    def from_snapshots(cls, snapshots: dict) -> "MembershipHistory":
        """Build from {date -> set(members)} full snapshots (point-in-time)."""
        items = sorted((pd.Timestamp(k), frozenset(_norm(t) for t in v))
                       for k, v in snapshots.items() if len(v))
        if not items:
            raise ValueError("no snapshots")
        obj = cls(current=set(items[-1][1]),
                  changes=pd.DataFrame(columns=["date", "added", "removed"]))
        obj._snapshots = items
        obj._snap_dates = [d for d, _ in items]
        obj.source = "snapshots"
        return obj

    @classmethod
    def from_github(cls) -> "MembershipHistory":
        listing = _get_json(GH_API)
        url = None
        for f in listing:
            name = f.get("name", "").lower()
            if name.endswith(".csv") and "historical components" in name:
                url = f.get("download_url")
                break
        if not url:
            raise RuntimeError("fja05680/sp500 historical-components CSV not found")
        df = pd.read_csv(io.StringIO(_get_text(url)))
        date_col, tick_col = df.columns[0], df.columns[1]
        snaps = {}
        for _, row in df.iterrows():
            d = pd.to_datetime(row[date_col], errors="coerce")
            if pd.isna(d):
                continue
            toks = {t.strip() for t in str(row[tick_col]).split(",") if t.strip()}
            if toks:
                snaps[d] = toks
        m = cls.from_snapshots(snaps)
        m.source = "github:fja05680/sp500"
        return m

    @classmethod
    def from_wikipedia(cls) -> "MembershipHistory":
        tables = pd.read_html(io.StringIO(_get_text(WIKI)))
        current = set(tables[0]["Symbol"].map(_norm))
        m = cls(current, cls._parse_changes(tables))
        m.source = "wikipedia"
        return m

    @staticmethod
    def _parse_changes(tables) -> pd.DataFrame:
        for tbl in tables[1:]:
            cols = ["|".join(map(str, c)) if isinstance(c, tuple) else str(c) for c in tbl.columns]
            joined = " ".join(cols).lower()
            if "added" in joined and "removed" in joined and "date" in joined:
                df = tbl.copy()
                df.columns = cols
                date_c = next(c for c in cols if "date" in c.lower())
                add_c = next((c for c in cols if "added" in c.lower() and "ticker" in c.lower()),
                             next((c for c in cols if "added" in c.lower()), None))
                rem_c = next((c for c in cols if "removed" in c.lower() and "ticker" in c.lower()),
                             next((c for c in cols if "removed" in c.lower()), None))
                return pd.DataFrame({"date": df[date_c],
                                     "added": df[add_c] if add_c else None,
                                     "removed": df[rem_c] if rem_c else None})
        return pd.DataFrame(columns=["date", "added", "removed"])


def load_membership(verbose=True):
    """Try GitHub (primary) then Wikipedia (fallback). Returns a MembershipHistory or None."""
    for loader in (MembershipHistory.from_github, MembershipHistory.from_wikipedia):
        try:
            m = loader()
            if len(m.current) > 100:        # sanity check
                if verbose:
                    print(f"  membership source: {m.source} ({len(m.current)} current members)")
                return m
        except Exception as e:
            if verbose:
                print(f"  membership source {getattr(loader, '__name__', '?')} failed: {e}")
    return None
