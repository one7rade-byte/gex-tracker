"""
P8(c) robustness: STRONG_BUY RSI leg < 40 instead of < 50.

Checks the p8_refire_veto.py result for (1) threshold fragility (RSI 35/40/45/50),
(2) episode level (overlapping day-level rows can be carried by a few episodes),
(3) whole episodes lost (upside missed when an episode never reaches RSI<40),
(4) per-year split of the RSI 40-50 fires, (5) the live regime_log fires.

Run from repo root: python3 research/p8c_rsi40_robustness.py
"""
import json
import numpy as np
import pandas as pd
from collections import OrderedDict

d = pd.read_csv("deep_history_backtest_log.csv", parse_dates=["date"])
C = d.spy_close.values.astype(float)
N = len(d)


def calc_rsi(c, period=14):
    g = np.maximum(np.diff(c), 0)
    l = np.maximum(-np.diff(c), 0)
    ag, al = g[-period:].mean(), l[-period:].mean()
    return 100.0 if al == 0 else 100 - 100 / (1 + ag / al)


d["rsi"] = [calc_rsi(C[i - 14:i + 1]) if i >= 14 else np.nan for i in range(N)]
d["fwd20"] = (d.spy_close.shift(-20) / d.spy_close - 1) * 100
d["fwd60"] = (d.spy_close.shift(-60) / d.spy_close - 1) * 100
mae = [np.nan] * N
for i in range(N - 20):
    mae[i] = (C[i + 1:i + 21].min() / C[i] - 1) * 100
d["mae20"] = mae
d["era"] = d.date.dt.year.map(lambda y: "pre2010" if y < 2010 else ("2010-17" if y < 2018 else "2018+"))
leg = (d.composite_score >= 1) & (d.vix > 17)
OUT = OrderedDict()
lines = []
P = lambda s="": lines.append(s)


def s(x):
    x = x[x.fwd20.notna()]
    if not len(x):
        return "n=0"
    return (f"n={len(x):4d} hit {100*(x.fwd20>0).mean():5.1f}% fwd20 {x.fwd20.mean():+5.2f} med {x.fwd20.median():+5.2f} "
            f"fwd60 {x.fwd60.mean():+5.2f} MAE20 {x.mae20.mean():+5.2f} P(<=-3) {100*(x.mae20<=-3).mean():5.1f}%")


def episodes(fire, gap=10):
    ep = np.full(N, -1)
    cur, last = -1, None
    for i in range(N):
        if fire[i]:
            if last is None or i - last > gap:
                cur += 1
            last = i
            ep[i] = cur
    return ep


for name, skew_leg in (("SB", d["skew"] > 138), ("SBX", pd.Series(True, index=d.index))):
    P(f"===== {name} =====")
    for era in (["2010-17", "2018+"] if name == "SB" else ["pre2010", "2010-17", "2018+"]):
        em = d.era == era
        P(f"--- {name} {era}: base {s(d[em])}")
        for lo, hi in ((0, 35), (0, 40), (0, 45), (0, 50), (35, 40), (40, 45), (45, 50)):
            m = leg & skew_leg & (d.rsi >= lo) & (d.rsi < hi) & em
            P(f"  RSI [{lo:2d},{hi:2d})  {s(d[m])}")
    # episode level (2010+ for SB, full for SBX) on the CURRENT rule's episodes
    fire = (leg & skew_leg & (d.rsi < 50)).values
    ep = episodes(fire)
    rows = []
    for e in range(ep.max() + 1):
        idx = np.where(ep == e)[0]
        x = d.iloc[idx]
        k = x[x.rsi < 40]
        sp = x[x.rsi >= 40]
        rows.append(dict(first=str(x.date.iloc[0].date()), era=x.era.iloc[0], n=len(x), n40=len(k),
                         first_fwd20=x.fwd20.iloc[0],
                         first40_fwd20=k.fwd20.iloc[0] if len(k) else np.nan,
                         first40_mae=k.mae20.iloc[0] if len(k) else np.nan,
                         k_fwd20=k.fwd20.mean() if len(k) else np.nan,
                         s_fwd20=sp.fwd20.mean() if len(sp) else np.nan,
                         k_mae=k.mae20.mean() if len(k) else np.nan,
                         s_mae=sp.mae20.mean() if len(sp) else np.nan,
                         first_mae=x.mae20.iloc[0]))
    E = pd.DataFrame(rows)
    P(f"--- {name} episode level (current-rule episodes: {len(E)})")
    for era in sorted(E.era.unique()):
        e = E[E.era == era]
        both = e[e.k_fwd20.notna() & e.s_fwd20.notna()]
        lost = e[e.n40 == 0]
        has = e[e.n40 > 0]
        P(f"  {era}: episodes {len(e)}, reach RSI<40 {len(has)}, never reach {len(lost)}")
        if len(both):
            P(f"    episodes with both kinds ({len(both)}): mean of episode-avg fwd20 RSI<40 {both.k_fwd20.mean():+.2f} vs RSI40-50 "
              f"{both.s_fwd20.mean():+.2f}; MAE {both.k_mae.mean():+.2f} vs {both.s_mae.mean():+.2f}; "
              f"RSI<40 better fwd20 in {int((both.k_fwd20 > both.s_fwd20).sum())}/{len(both)}")
        if len(has):
            hh = has[has.first40_fwd20.notna()]
            P(f"    reaching episodes: current first fire fwd20 {hh.first_fwd20.mean():+.2f} MAE {hh.first_mae.mean():+.2f} | "
              f"first RSI<40 fire fwd20 {hh.first40_fwd20.mean():+.2f} MAE {hh.first40_mae.mean():+.2f} (n={len(hh)})")
        if len(lost):
            ll = lost[lost.first_fwd20.notna()]
            P(f"    never-reach episodes (lost as STRONG_BUY): first-fire fwd20 avg {ll.first_fwd20.mean():+.2f} "
              f"hit {100*(ll.first_fwd20>0).mean():.0f}% MAE {ll.first_mae.mean():+.2f} (n={len(ll)})")
    OUT[name + "_episodes"] = E.round(2).replace({np.nan: None}).to_dict("records")
    # per-year RSI 40-50 fires (SB)
    if name == "SB":
        P("--- SB RSI 40-50 fires by year: n, avg fwd20, avg MAE20 | RSI<40 fires: n, avg fwd20, MAE20")
        m50 = leg & skew_leg & (d.rsi < 50)
        for y in sorted(d[m50].date.dt.year.unique()):
            ym = d.date.dt.year == y
            a = d[m50 & ym & (d.rsi >= 40) & d.fwd20.notna()]
            b = d[m50 & ym & (d.rsi < 40) & d.fwd20.notna()]
            P(f"  {y}: 40-50 n={len(a):3d} {a.fwd20.mean() if len(a) else float('nan'):+6.2f} {a.mae20.mean() if len(a) else float('nan'):+6.2f}"
              f" | <40 n={len(b):3d} {b.fwd20.mean() if len(b) else float('nan'):+6.2f} {b.mae20.mean() if len(b) else float('nan'):+6.2f}")

open("research/p8c_rsi40_robustness_output.txt", "w").write("\n".join(lines) + "\n")
json.dump(OUT, open("research/p8c_rsi40_robustness_results.json", "w"), indent=1, default=str)
print("\n".join(lines))
