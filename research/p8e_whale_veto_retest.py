"""
P8e re-test (IDEA_BACKLOG): whale-flow vetoes on RSI<40 STRONG_BUY-proxy fires, with the
proxy extended through 2026-12-23 (research/deep_proxy_extended.csv, see deep_proxy_extend.py).

Vetoes (flow_history.csv, 10d % change of the ratio; same definitions as P8 / P6):
  V_OR  SMH/SPY10 <= -6  OR  defensive/cyclical10 >= +3
  V_QC  QQQ/SPY10 <= -2  AND HYG/IEF10 <= -1
  V_RC  SMH/SPY10 <= -6 AND RSP/SPY10 >= +2.5 AND HYG/IEF10 <= -1
  V_C   HYG/IEF10 <= -1
Fire sets: SB40 = composite>=1 & VIX>17 & SKEW>138 & RSI14(simple avg)<40  (PR #9 rule, no GEX leg)
           SBX40 = same without SKEW;  SB = RSI<50 (current live rule) for reference.

PASS BAR (fixed before running): a veto passes only if
  (1) in SBX40 2007-09, SBX40 2010-17, SBX40 2018+ and SB40 2018+ the suppressed fires have
      lower fwd20 AND worse MAE20 than the kept fires;
  (2) month-block bootstrap 95% CI of (kept - suppressed) fwd20 excludes zero in SBX40 2018+;
  (3) suppressed months lose (avg fwd20 < 0) in >= 60% of suppressed months, SBX40 2018+.
Fallback (label, not veto; same idea as P12): suppressed MAE20 worse in all 4 cuts AND the
bootstrap CI of the MAE20 gap excludes zero in SBX40 2018+.

Outcomes: fwd10, fwd20 (close-to-close), MAE20 = worst close t+1..t+20. Windows that have not
closed by 2026-12-23 are excluded (reported). Days without flow data are never vetoed.

Run from repo root: python3 research/p8e_whale_veto_retest.py
"""
import json
from collections import OrderedDict

import numpy as np
import pandas as pd

rng = np.random.default_rng(7)
OUT = OrderedDict()
lines = []
P = lambda s="": lines.append(s)

d = pd.read_csv("research/deep_proxy_extended.csv", parse_dates=["date"])
C = d.spy_close.values.astype(float)
N = len(d)


def calc_rsi(c, period=14):  # replica of deep_history_backtest.calc_rsi (simple average)
    g = np.maximum(np.diff(c), 0)
    l = np.maximum(-np.diff(c), 0)
    ag, al = g[-period:].mean(), l[-period:].mean()
    return 100.0 if al == 0 else 100 - 100 / (1 + ag / al)


d["rsi"] = [calc_rsi(C[i - 14:i + 1]) if i >= 14 else np.nan for i in range(N)]
for h in (10, 20):
    d[f"fwd{h}"] = (d.spy_close.shift(-h) / d.spy_close - 1) * 100
mae = np.full(N, np.nan)
for i in range(N - 20):
    mae[i] = (C[i + 1:i + 21].min() / C[i] - 1) * 100
d["mae20"] = mae

f = pd.read_csv("flow_history.csv", parse_dates=["date"])
for col, nm in (("smh_spy", "smh10"), ("rsp_spy", "rsp10"), ("hyg_ief", "hi10"),
                ("defensive_cyclical", "dc10"), ("qqq_spy", "qs10")):
    f[nm] = (f[col] / f[col].shift(10) - 1) * 100
d = d.merge(f[["date", "smh10", "rsp10", "hi10", "dc10", "qs10"]], on="date", how="left")


def era(dt):
    if dt >= pd.Timestamp("2026-08-22"):
        return "splice"
    return "pre2007" if dt.year < 2007 else "2007-09" if dt.year < 2010 else "2010-17" if dt.year < 2018 else "2018+"


d["era"] = d.date.apply(era)
d["era2"] = d.era.replace({"splice": "2018+"})  # 2018+ including the splice

leg = (d.composite_score >= 1) & (d.vix > 17)
FIRE = OrderedDict(
    SB=leg & (d.rsi < 50) & (d["skew"] > 138),
    SB40=leg & (d.rsi < 40) & (d["skew"] > 138),
    SBX40=leg & (d.rsi < 40),
)
V = OrderedDict(
    V_OR=((d.smh10 <= -6) | (d.dc10 >= 3)).fillna(False),
    V_QC=((d.qs10 <= -2) & (d.hi10 <= -1)).fillna(False),
    V_RC=((d.smh10 <= -6) & (d.rsp10 >= 2.5) & (d.hi10 <= -1)).fillna(False),
    V_C=(d.hi10 <= -1).fillna(False),
)
has_flow = d.hi10.notna() & d.smh10.notna() & d.qs10.notna()


def st(m):
    x = d[m & d.fwd20.notna()]
    if not len(x):
        return OrderedDict(n=0)
    return OrderedDict(n=int(len(x)), months=int(x.date.dt.to_period("M").nunique()),
                       hit20=round(100 * (x.fwd20 > 0).mean(), 1), fwd10=round(x.fwd10.mean(), 2),
                       fwd20=round(x.fwd20.mean(), 2), med20=round(x.fwd20.median(), 2),
                       mae20=round(x.mae20.mean(), 2), p_mae3=round(100 * (x.mae20 <= -3).mean(), 1),
                       p_mae5=round(100 * (x.mae20 <= -5).mean(), 1))


def fmt(tag, s):
    if not s.get("n"):
        return f"    {tag:<16} n=0"
    return (f"    {tag:<16} n={s['n']:4d} ({s['months']:3d} mo) hit {s['hit20']:5.1f}% fwd10 {s['fwd10']:+6.2f} "
            f"fwd20 {s['fwd20']:+6.2f} (med {s['med20']:+6.2f}) MAE20 {s['mae20']:+6.2f} "
            f"P(<=-3) {s['p_mae3']:5.1f}% P(<=-5) {s['p_mae5']:5.1f}%")


def boot(kept, supp, col, B=4000):
    """month-block bootstrap of mean(kept) - mean(supp)"""
    k = d[kept & d.fwd20.notna()]
    s = d[supp & d.fwd20.notna()]
    if len(k) < 3 or len(s) < 3:
        return None
    km = {p: g[col].values for p, g in k.groupby(k.date.dt.to_period("M"))}
    sm = {p: g[col].values for p, g in s.groupby(s.date.dt.to_period("M"))}
    kk, ss = list(km.values()), list(sm.values())
    res = []
    for _ in range(B):
        a = np.concatenate([kk[j] for j in rng.integers(0, len(kk), len(kk))])
        b = np.concatenate([ss[j] for j in rng.integers(0, len(ss), len(ss))])
        res.append(a.mean() - b.mean())
    return [round(float(np.percentile(res, 2.5)), 2), round(float(np.percentile(res, 97.5)), 2)]


P("P8e re-test: whale-flow vetoes on STRONG_BUY proxies, deep log + live splice through "
  f"{d.date.max().date()} (splice rows: {int((d.src == 'live_splice').sum())})")
CUTS = [("SBX40", "2007-09"), ("SBX40", "2010-17"), ("SBX40", "2018+"), ("SB40", "2018+"),
        ("SB", "2018+"), ("SBX40", "splice"), ("SB40", "splice"), ("SB", "splice")]
for vn, vm in V.items():
    P(f"\n===== {vn} =====")
    OUT[vn] = OrderedDict()
    for fn, en in CUTS:
        col = "era" if en == "splice" else "era2"
        em = (d[col] == en) & has_flow
        fire = FIRE[fn] & em
        base = em & d.fwd20.notna()
        kept, supp = fire & ~vm, fire & vm
        r = OrderedDict(base=st(base), all=st(fire), kept=st(kept), supp=st(supp))
        r["share_supp"] = round(100 * supp.sum() / max(fire.sum(), 1), 1)
        r["open_fires_excluded"] = int((fire & d.fwd20.isna()).sum())
        if en != "splice":
            r["ci_fwd20_kept_minus_supp"] = boot(kept, supp, "fwd20")
            r["ci_mae20_kept_minus_supp"] = boot(kept, supp, "mae20")
            x = d[supp & d.fwd20.notna()]
            if len(x):
                mo = x.groupby(x.date.dt.to_period("M")).fwd20.mean()
                r["supp_months"] = int(len(mo))
                r["supp_months_losing_pct"] = round(100 * (mo < 0).mean(), 1)
        OUT[vn][f"{fn} {en}"] = r
        P(f"  --- {fn} {en}  (suppressed {r['share_supp']}% of fires; open windows excluded "
          f"{r['open_fires_excluded']})")
        for k in ("base", "all", "kept", "supp"):
            P(fmt(k, r[k]))
        if en != "splice":
            P(f"    CI(kept-supp) fwd20 {r['ci_fwd20_kept_minus_supp']}  MAE20 {r['ci_mae20_kept_minus_supp']}  "
              f"supp months losing {r.get('supp_months_losing_pct')}% of {r.get('supp_months')}")

# ---- pass bar
P("\n===== PASS BAR =====")
for vn in V:
    o = OUT[vn]
    c1 = all(o[c]["supp"].get("n", 0) > 0 and o[c]["kept"].get("n", 0) > 0 and
             o[c]["supp"]["fwd20"] < o[c]["kept"]["fwd20"] and o[c]["supp"]["mae20"] < o[c]["kept"]["mae20"]
             for c in ("SBX40 2007-09", "SBX40 2010-17", "SBX40 2018+", "SB40 2018+"))
    ci = o["SBX40 2018+"]["ci_fwd20_kept_minus_supp"]
    c2 = ci is not None and ci[0] > 0
    c3 = o["SBX40 2018+"].get("supp_months_losing_pct", 0) >= 60
    l1 = all(o[c]["supp"].get("n", 0) > 0 and o[c]["supp"]["mae20"] < o[c]["kept"]["mae20"]
             for c in ("SBX40 2007-09", "SBX40 2010-17", "SBX40 2018+", "SB40 2018+"))
    cm = o["SBX40 2018+"]["ci_mae20_kept_minus_supp"]
    l2 = cm is not None and cm[0] > 0
    OUT[vn]["bar"] = dict(c1=c1, c2=c2, c3=c3, veto_pass=c1 and c2 and c3, label_pass=l1 and l2)
    P(f"  {vn}: (1) both sides all cuts {c1}  (2) fwd20 CI>0 {c2} {ci}  (3) >=60% losing months {c3}  "
      f"-> VETO {'PASS' if c1 and c2 and c3 else 'FAIL'};  label fallback (MAE all cuts {l1}, CI {cm}) "
      f"-> {'PASS' if l1 and l2 else 'FAIL'}")

# ---- SBX40 2018+ suppressed months, cluster view
for vn in ("V_OR", "V_QC"):
    m = FIRE["SBX40"] & (d.era2 == "2018+") & V[vn] & d.fwd20.notna()
    x = d[m]
    cl = x.groupby(x.date.dt.strftime("%Y-%m")).agg(n=("fwd20", "size"), fwd20=("fwd20", "mean"),
                                                      mae20=("mae20", "mean")).round(2)
    P(f"\nSBX40 2018+ (incl. splice) {vn} SUPPRESSED by month:\n" + cl.to_string())
    OUT[f"{vn}_SBX40_2018_months"] = cl.to_dict(orient="index")

# ---- splice period: every proxy fire day with flags (this is the new data)
P("\n===== Splice period (2026-08-24..) SB / SB40 / SBX40 fire days =====")
sp = d[(d.era == "splice") & (FIRE["SB"] | FIRE["SBX40"])]
rows = []
for i, r in sp.iterrows():
    fl = [k for k in V if V[k][i]]
    tags = [k for k in FIRE if FIRE[k][i]]
    rows.append(dict(date=str(r.date.date()), close=round(r.spy_close, 2), rsi=round(r.rsi, 1), comp=r.composite_score,
                     skew=r["skew"], sets=tags, vetoes=fl, fwd10=None if np.isnan(r.fwd10) else round(r.fwd10, 2),
                     fwd20=None if np.isnan(r.fwd20) else round(r.fwd20, 2),
                     mae20=None if np.isnan(r.mae20) else round(r.mae20, 2)))
    P(f"  {rows[-1]}")
OUT["splice_fires"] = rows

# ---- live STRONG_BUY days (regime_log) with veto flags and outcomes from flow_history closes
P("\n===== Live STRONG_BUY days (regime_log.csv) =====")
rl = pd.read_csv("regime_log.csv", parse_dates=["date"]).drop_duplicates("date", keep="last")
L = rl[rl.regime_signal == "STRONG_BUY"][["date", "spy_rsi", "composite_score"]].merge(
    d[["date", "spy_close", "fwd10", "fwd20", "mae20"] + list(V.keys() and [])], on="date", how="left")
idx = d.set_index("date")
liv = []
for _, r in L.iterrows():
    if r.date not in idx.index:
        continue
    i = d.index[d.date == r.date][0]
    fl = [k for k in V if V[k][i]]
    liv.append(dict(date=str(r.date.date()), rsi=r.spy_rsi, fl=fl, fwd10=d.fwd10[i], fwd20=d.fwd20[i], mae20=d.mae20[i]))
lv = pd.DataFrame(liv)
for k in V:
    lv[k] = lv.fl.apply(lambda z: k in z)
for k in V:
    for on in (True, False):
        x = lv[lv[k] == on]
        x20, x10 = x[x.fwd20.notna()], x[x.fwd10.notna()]
        P(f"  {k} {'ON ' if on else 'off'}: n={len(x)}  20d n={len(x20)} hit {100 * (x20.fwd20 > 0).mean() if len(x20) else float('nan'):.1f}% "
          f"avg {x20.fwd20.mean() if len(x20) else float('nan'):+.2f} MAE20 {x20.mae20.mean() if len(x20) else float('nan'):+.2f} | "
          f"10d n={len(x10)} avg {x10.fwd10.mean() if len(x10) else float('nan'):+.2f}")
OUT["live_strong_buy"] = [{**z, "fwd10": None if pd.isna(z["fwd10"]) else round(float(z["fwd10"]), 2),
                           "fwd20": None if pd.isna(z["fwd20"]) else round(float(z["fwd20"]), 2),
                           "mae20": None if pd.isna(z["mae20"]) else round(float(z["mae20"]), 2)} for z in liv]
for z in OUT["live_strong_buy"]:
    P(f"  {z['date']} rsi {z['rsi']:.1f} vetoes {','.join(z['fl']) or '-':<14} fwd10 {z['fwd10']} fwd20 {z['fwd20']} MAE20 {z['mae20']}")

open("research/p8e_whale_veto_retest_output.txt", "w").write("\n".join(lines) + "\n")
json.dump(OUT, open("research/p8e_whale_veto_retest_results.json", "w"), indent=1, default=str)
print("\n".join(lines))
