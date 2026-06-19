#!/usr/bin/env python3
"""
Offline tests for the survivorship-bias fix (no network).

Validates (1) point-in-time membership reconstruction from a changes log, and
(2) that the backtest actually refuses to hold a stock before it joined the index.

Run:  python tests/test_membership.py
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from wsf.sp500_history import MembershipHistory       # noqa: E402
from wsf import backtest as bt                         # noqa: E402


def test_reconstruction():
    # Today's members AFTER both changes below.
    current = {"C", "D", "E"}
    changes = pd.DataFrame([
        {"date": "2024-01-01", "added": "D", "removed": "A"},
        {"date": "2025-03-01", "added": "E", "removed": "B"},
    ])
    h = MembershipHistory(current, changes)
    assert h.members_on("2023-06-01") == {"A", "B", "C"}, h.members_on("2023-06-01")
    assert h.members_on("2024-06-01") == {"B", "C", "D"}, h.members_on("2024-06-01")
    assert h.members_on("2025-06-01") == {"C", "D", "E"}, h.members_on("2025-06-01")
    # handles a change row with only an addition (NaN removal)
    h2 = MembershipHistory({"X", "Y"}, pd.DataFrame([{"date": "2022-01-01", "added": "Y", "removed": np.nan}]))
    assert h2.members_on("2021-01-01") == {"X"}
    print("  reconstruction ✔  (A/B/C → B/C/D → C/D/E across the two change dates)")


def test_snapshot_mode():
    # GitHub source delivers full point-in-time snapshots; verify lookup.
    snaps = {
        "2010-01-01": {"A", "B", "C"},
        "2015-06-01": {"A", "C", "D"},   # B removed, D added
        "2020-01-01": {"C", "D", "E"},   # A removed, E added
    }
    h = MembershipHistory.from_snapshots(snaps)
    assert h.members_on("2009-01-01") == {"A", "B", "C"}   # before first -> earliest
    assert h.members_on("2012-01-01") == {"A", "B", "C"}
    assert h.members_on("2016-01-01") == {"A", "C", "D"}
    assert h.members_on("2021-01-01") == {"C", "D", "E"}
    assert h.current == {"C", "D", "E"}
    print("  snapshot mode ✔  (point-in-time lookup across 3 snapshots)")


def test_mask_blocks_premembership_holdings():
    dates = pd.to_datetime([f"2020-{m:02d}-28" for m in range(1, 10)])  # 9 months
    cols = ["A", "B", "E"]
    # E pays a huge return; A/B tiny. A naive model would always want E.
    monthly_ret = pd.DataFrame({"A": 0.01, "B": 0.005, "E": 0.20}, index=dates)
    factor = pd.DataFrame({"A": 1.0, "B": 2.0, "E": 3.0}, index=dates)  # E always ranked top

    # E only joins the index on 2020-05-28.
    membership = MembershipHistory({"A", "B", "E"},
                                   pd.DataFrame([{"date": "2020-05-28", "added": "E", "removed": np.nan}]))
    mask = membership.monthly_mask(dates, cols)
    assert not mask.loc[dates[0], "E"] and mask.loc[dates[-1], "E"], "mask wrong for E"

    # top-1 selection, no costs for a clean comparison
    biased, _ = bt.run_strategy(monthly_ret, factor, quantile=0.34, cost_bps=0.0, mask=None, min_names=2)
    pit, _ = bt.run_strategy(monthly_ret, factor, quantile=0.34, cost_bps=0.0, mask=mask, min_names=2)

    # Biased model holds E every month (~0.20); PIT model can't until E joins,
    # so its early months earn ~0.005 instead -> strictly lower total return.
    assert biased.sum() > pit.sum() + 0.10, (biased.sum(), pit.sum())
    print(f"  mask blocks pre-membership holdings ✔  (biased Σ={biased.sum():.2f} > "
          f"point-in-time Σ={pit.sum():.2f})")


def test_runall_with_membership_runs():
    # small smoke test that run_all accepts membership end to end
    rng = np.random.default_rng(0)
    dates = pd.bdate_range("2015-01-01", periods=900)
    prices = pd.DataFrame(
        100 * np.exp(np.cumsum(rng.normal(0.0003, 0.01, (len(dates), 6)), axis=0)),
        index=dates, columns=list("UVWXYZ"))
    membership = MembershipHistory(set("UVWXYZ"),
                                   pd.DataFrame([{"date": "2017-01-01", "added": "Z", "removed": np.nan}]))
    res = bt.run_all(prices, quantile=0.34, cost_bps=10, membership=membership, min_names=2)
    assert "Price Composite" in res and len(res["Price Composite"]["returns"]) > 10
    print("  run_all(membership=…) end-to-end ✔")


if __name__ == "__main__":
    test_reconstruction()
    test_snapshot_mode()
    test_mask_blocks_premembership_holdings()
    test_runall_with_membership_runs()
    print("\nAll membership tests passed ✔")
