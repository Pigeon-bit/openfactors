"""
Point-in-time backtest of the PRICE-BASED factors.

Why only price factors? An honest backtest must use data as it was known on each
historical date. With free sources we have full *price* history, so momentum,
low-volatility, trend, and distance-from-high can be replayed correctly. We do
NOT have free historical snapshots of analyst price targets or, crucially, EPS
estimate revisions — so the two sleeves Conviction 2.0 weights most heavily
cannot be backtested here. This module therefore tests the price-based subset of
the model (and is upfront about it in BACKTEST.md).

Design: monthly rebalance, long-only top-quantile equal-weight portfolios, net of
transaction costs, benchmarked against the equal-weight universe and SPY. All
factor values at month t use only data through month t (no look-ahead).
"""
from __future__ import annotations

import base64
import io
import math

import numpy as np
import pandas as pd

PERIODS = 12  # monthly


# --------------------------------------------------------------------------- #
# Price loading (live) — synthetic tests inject a panel directly.
# --------------------------------------------------------------------------- #
def load_price_panel(tickers, start="2010-01-01", end=None) -> pd.DataFrame:
    import yfinance as yf
    data = yf.download(tickers, start=start, end=end, auto_adjust=True,
                       progress=False, group_by="ticker", threads=True)
    if isinstance(data.columns, pd.MultiIndex):
        close = pd.DataFrame({t: data[t]["Close"] for t in tickers if t in data.columns.levels[0]})
    else:  # single ticker
        close = data[["Close"]].rename(columns={"Close": tickers[0]})
    return close.dropna(how="all")


def _month_rule() -> str:
    # "ME" in pandas >= 2.2; "M" in older versions.
    try:
        return "ME" if tuple(int(x) for x in pd.__version__.split(".")[:2]) >= (2, 2) else "M"
    except Exception:
        return "M"


def to_month_end(prices) -> pd.DataFrame:
    return prices.resample(_month_rule()).last()


# --------------------------------------------------------------------------- #
# Factors (each returns a dates x tickers DataFrame; row t uses data <= t)
# --------------------------------------------------------------------------- #
def f_momentum(mp):   return mp.shift(1) / mp.shift(12) - 1.0        # 12-1
def f_low_vol(mp):    return -(mp.pct_change().rolling(12).std())     # higher=calmer
def f_trend(mp):      return mp / mp.rolling(10).mean() - 1.0         # above ~200d MA
def f_dist_high(mp):  return mp / mp.rolling(12).max() - 1.0          # near highs

FACTORS = {"Momentum": f_momentum, "Low Vol": f_low_vol,
           "Trend": f_trend, "Near-High": f_dist_high}


def _row_z(df):
    return df.sub(df.mean(axis=1), axis=0).div(df.std(axis=1).replace(0, np.nan), axis=0)


def composite_factor(mp):
    """Equal-weight z-score blend of the four price factors (price subset of Conviction 2.0)."""
    zs = [_row_z(fn(mp)) for fn in FACTORS.values()]
    return sum(zs) / len(zs)


# --------------------------------------------------------------------------- #
# Return construction with delisting / data-artifact guards
# --------------------------------------------------------------------------- #
def _returns(px, max_abs=2.0):
    """Month-over-month returns from an already price-filtered panel.

    Two guards make survivorship-free mode safe with gappy free data:
      * a return is only formed between two *consecutive valid* month-end prices,
        so a delisting gap (or a reused ticker relisting at a different price)
        can't manufacture a phantom jump;
      * any |return| > max_abs is treated as a data error and dropped.
    Dropped returns become NaN and are simply excluded from that month's mean and
    from selection — i.e. a name leaves the book once its clean data ends.
    """
    r = px.pct_change()
    valid = px.notna() & px.shift(1).notna()
    r = r.where(valid)
    return r.where(r.abs() <= max_abs)


def monthly_returns(mp, min_price=1.0, max_abs=2.0):
    """Clean monthly returns: drop sub-min_price (penny/dead) prices, then _returns."""
    return _returns(mp.where(mp >= min_price), max_abs)


# --------------------------------------------------------------------------- #
# Backtest core
# --------------------------------------------------------------------------- #
def run_strategy(monthly_ret, factor, quantile=0.2, cost_bps=10.0, mask=None, min_names=10):
    """Long-only top-quantile, monthly rebalance, net of costs.

    factor[t] selects names; portfolio earns monthly_ret[t+1]. Returns a monthly
    return series and the average one-way turnover. If ``mask`` (months x tickers
    bool) is given, only names that were index members at the formation date are
    eligible — this is the survivorship-bias-free path.
    """
    dates = monthly_ret.index
    out_r, out_i, turns = [], [], []
    prev_w = pd.Series(dtype="float64")
    for i in range(len(dates) - 1):
        d, dn = dates[i], dates[i + 1]
        if d not in factor.index:
            continue
        f = factor.loc[d].dropna()
        nxt = monthly_ret.loc[dn].dropna()
        if mask is not None and d in mask.index:
            elig = set(mask.columns[mask.loc[d].values.astype(bool)])
            f = f[f.index.isin(elig)]
            nxt = nxt[nxt.index.isin(elig)]
        common = f.index.intersection(nxt.index)
        if len(common) < min_names:
            continue
        f = f.loc[common]
        k = max(1, int(round(len(f) * quantile)))
        sel = f.sort_values(ascending=False).head(k).index
        w = pd.Series(1.0 / len(sel), index=sel)
        alln = prev_w.index.union(w.index)
        turnover = (w.reindex(alln, fill_value=0) - prev_w.reindex(alln, fill_value=0)).abs().sum()
        cost = turnover * (cost_bps / 10000.0)
        out_r.append(float(nxt.reindex(sel).mean()) - cost)
        out_i.append(dn)
        turns.append(turnover)
        prev_w = w
    series = pd.Series(out_r, index=pd.DatetimeIndex(out_i))
    return series, (float(np.mean(turns)) if turns else 0.0)


def metrics(r, bench=None):
    r = r.dropna()
    if len(r) < 2:
        return {k: float("nan") for k in
                ("CAGR", "Vol", "Sharpe", "MaxDD", "Months", "TotalReturn", "HitRate", "ExcessCAGR")}
    eq = (1 + r).cumprod()
    n = len(r)
    cagr = eq.iloc[-1] ** (PERIODS / n) - 1
    vol = r.std() * math.sqrt(PERIODS)
    sharpe = (r.mean() * PERIODS) / vol if vol > 0 else float("nan")
    maxdd = (eq / eq.cummax() - 1).min()
    out = {"CAGR": cagr, "Vol": vol, "Sharpe": sharpe, "MaxDD": maxdd,
           "Months": n, "TotalReturn": eq.iloc[-1] - 1, "HitRate": float("nan"),
           "ExcessCAGR": float("nan")}
    if bench is not None:
        b = bench.reindex(r.index).dropna()
        if len(b) >= 2:
            rr = r.reindex(b.index)
            out["HitRate"] = float((rr > b).mean())
            bcagr = (1 + b).cumprod().iloc[-1] ** (PERIODS / len(b)) - 1
            out["ExcessCAGR"] = cagr - bcagr
    return out


def run_all(prices: pd.DataFrame, spy: pd.Series | None = None,
            quantile=0.2, cost_bps=10.0, membership=None, min_names=10,
            min_price=1.0, max_abs=2.0) -> dict:
    mp = to_month_end(prices)
    px = mp.where(mp >= min_price)                     # drop penny/dead/delisted-junk prices
    monthly_ret = _returns(px, max_abs)                # delisting- & artifact-safe returns

    # Point-in-time membership mask (survivorship-bias-free) when provided.
    mask = None
    if membership is not None:
        mask = membership.monthly_mask(monthly_ret.index, monthly_ret.columns)
        m_prev = mask.shift(1).fillna(False)          # members as of the prior month-end
        eqw = monthly_ret.where(m_prev).mean(axis=1).dropna()
    else:
        eqw = monthly_ret.mean(axis=1).dropna()       # equal-weight current-universe benchmark

    results = {}
    for name, fn in FACTORS.items():
        r, turn = run_strategy(monthly_ret, fn(px), quantile, cost_bps, mask=mask, min_names=min_names)
        results[name] = {"returns": r, "turnover": turn}
    rc, tc = run_strategy(monthly_ret, composite_factor(px), quantile, cost_bps, mask=mask, min_names=min_names)
    results["Price Composite"] = {"returns": rc, "turnover": tc}
    results["Equal-Weight (benchmark)"] = {"returns": eqw, "turnover": 0.0}
    if spy is not None and len(spy):
        spy_m = to_month_end(spy.to_frame("SPY")).pct_change()["SPY"].dropna()
        results["SPY"] = {"returns": spy_m, "turnover": 0.0}

    bench = results["Equal-Weight (benchmark)"]["returns"]
    for name, d in results.items():
        d["metrics"] = metrics(d["returns"], bench if name != "Equal-Weight (benchmark)" else None)
        d["equity"] = (1 + d["returns"].dropna()).cumprod()
    return results


# --------------------------------------------------------------------------- #
# Reporting
# --------------------------------------------------------------------------- #
def _fmt_pct(x): return "—" if x is None or (isinstance(x, float) and math.isnan(x)) else f"{x*100:.1f}%"
def _fmt_num(x, d=2): return "—" if x is None or (isinstance(x, float) and math.isnan(x)) else f"{x:.{d}f}"


def metrics_table(results) -> pd.DataFrame:
    rows = []
    for name, d in results.items():
        m = d["metrics"]
        rows.append({"Strategy": name, "CAGR": m["CAGR"], "Vol": m["Vol"],
                     "Sharpe": m["Sharpe"], "MaxDD": m["MaxDD"],
                     "Excess CAGR": m["ExcessCAGR"], "Hit Rate": m["HitRate"],
                     "Avg Turnover": d["turnover"], "Months": m["Months"]})
    df = pd.DataFrame(rows).set_index("Strategy")
    return df.sort_values("Sharpe", ascending=False)


def plot_equity(results, path):
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
    except Exception:
        return None
    fig, ax = plt.subplots(figsize=(10, 5.5))
    order = sorted(results.items(), key=lambda kv: kv[1]["metrics"]["CAGR"]
                   if not math.isnan(kv[1]["metrics"]["CAGR"]) else -9, reverse=True)
    for name, d in order:
        eq = d["equity"]
        if len(eq) < 2:
            continue
        style = "--" if "benchmark" in name or name == "SPY" else "-"
        lw = 2.4 if name == "Price Composite" else 1.4
        ax.plot(eq.index, eq.values, style, label=name, linewidth=lw)
    ax.set_yscale("log")
    ax.set_title("Growth of $1 — price-factor backtest (monthly, net of costs)")
    ax.set_ylabel("Growth of $1 (log scale)")
    ax.legend(fontsize=8, loc="upper left")
    ax.grid(True, alpha=0.25)
    fig.tight_layout()
    fig.savefig(path, dpi=120)
    plt.close(fig)
    return path


def html_report(results, png_path, out_path, params):
    tbl = metrics_table(results)
    img_tag = ""
    try:
        with open(png_path, "rb") as fh:
            b64 = base64.b64encode(fh.read()).decode()
        img_tag = f'<img src="data:image/png;base64,{b64}" style="max-width:100%">'
    except Exception:
        pass
    rows = ""
    for name, m in tbl.iterrows():
        hi = ' style="background:#10261c"' if name == "Price Composite" else ""
        rows += (f"<tr{hi}><td>{name}</td><td>{_fmt_pct(m['CAGR'])}</td>"
                 f"<td>{_fmt_pct(m['Vol'])}</td><td>{_fmt_num(m['Sharpe'])}</td>"
                 f"<td>{_fmt_pct(m['MaxDD'])}</td><td>{_fmt_pct(m['Excess CAGR'])}</td>"
                 f"<td>{_fmt_pct(m['Hit Rate'])}</td><td>{_fmt_num(m['Avg Turnover'],2)}</td>"
                 f"<td>{int(m['Months'])}</td></tr>")
    html = f"""<!doctype html><meta charset=utf-8><title>WSF-Rankings backtest</title>
<style>body{{background:#0b0e14;color:#e6eaf2;font-family:-apple-system,Segoe UI,Roboto,sans-serif;max-width:1000px;margin:24px auto;padding:0 16px}}
h1{{font-size:20px}} .sub{{color:#8a94a7;font-size:13px}}
table{{border-collapse:collapse;width:100%;margin:16px 0;font-size:13px}}
th,td{{border-bottom:1px solid #222a3a;padding:8px 10px;text-align:right}} th:first-child,td:first-child{{text-align:left}}
th{{color:#8a94a7;text-transform:uppercase;font-size:11px}} .note{{color:#8a94a7;font-size:12px;line-height:1.5}}</style>
<h1>🏆 WSF-Rankings — price-factor backtest</h1>
<div class=sub>Monthly rebalance · long-only top {int(params['quantile']*100)}% · {params['cost_bps']:.0f} bps/side costs · {params['start']}→present</div>
<div class=sub><b>Mode:</b> {params.get('mode','current universe')}{(' · price coverage ' + format(params['coverage']*100, '.0f') + '%') if params.get('coverage') is not None else ''}</div>
{img_tag}
<table><thead><tr><th>Strategy</th><th>CAGR</th><th>Vol</th><th>Sharpe</th><th>Max DD</th><th>Excess CAGR</th><th>Hit Rate</th><th>Turnover</th><th>Months</th></tr></thead><tbody>{rows}</tbody></table>
<p class=note><b>What this tests:</b> the price-based factors only (momentum, low-vol, trend, near-high) and their equal-weight composite — the part of Conviction 2.0 that free data lets us replay without look-ahead. It does <b>not</b> test the estimate-revision or analyst sleeves (no free historical snapshots), which are Conviction 2.0's largest weights. "Excess CAGR" and "Hit Rate" are vs. the equal-weight universe. See BACKTEST.md for survivorship and other caveats. Not investment advice.</p>"""
    with open(out_path, "w") as fh:
        fh.write(html)
    return out_path
