"""
P0g(b)+(d) (IDEA_BACKLOG): does the cross-asset money-flow score add anything on top
of what quick_action.py already uses, and does it make STRONG_BUY more accurate?

Fixed before running (2026-12-19):
  A. DE-RISK OVERLAP. F = risk-appetite percentile < 20 (money to safety).
     C = CURVE CAUTION exactly as quick_action.curve_read (bear flattener, 250 sessions
     after an un-inversion of 60+ sessions, bull steepener with HYG/IEF 20d <= -1.5%).
     Day-level cells (C&F, C only, F only, neither): median fwd120, P(10%+ drop within
     120d), mean MAE120, mean fwd20.  Overlays: half exposure while flag on (decided at
     close, applied next day, no costs).
     F ADDS VALUE only if, on C-off days, F days have P(drop10/120) >= 1.5x the
     C-off&F-off days in BOTH 2010-17 and 2018+, AND "half on C or F" improves max DD by
     >= 3pp over "half on C" with CAGR cost <= 0.5pp/yr in BOTH eras.
  B. RISK-ON TRIGGER vs DEEP-DROP SWITCH (ATH drawdowns >= 8%, 2010+): per episode the
     dates/prices of Buy 1 (-8%), the deep-drop switch (5% under first RSI<30 close,
     Wilder RSI as in quick_action), and the first risk-on trigger (DD>=8% & score up
     0.5+ over 20d). fwd60/120 and MAE60 from each. Descriptive (n is small).
  C. STRONG_BUY FILTER. Deep proxies as P8(c)/P11 (deep_history_backtest_log.csv, 2010+,
     closes, no GEX): SB = composite>=1 & VIX>17 & SKEW>138 & SMA-RSI<50; SBX = without
     SKEW; plus RSI<40 versions. Split by flow percentile (<20 / 20-50 / >=50) and by
     20d score change (<0 / >=0). Live: signal_performance_log.csv STRONG_BUY/BUY_WATCH
     by the same splits. PASS bar (as P8): a split must beat its complement on fwd20 AND
     MAE20 in SBX 2010-17, SBX 2018+ and SB 2018+, and not be contradicted live.
Run from repo root: python3 research/p0g_flow_overlap.py
"""
import json
import os
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "money_flow"))
import flow_study as fs  # noqa: E402

OUT, L = {}, []


def P(s=""):
    L.append(s)
    print(s)


rows = fs.load()
raw, z, score, pct = fs.compute(rows)
fl = pd.DataFrame({"date": pd.to_datetime([r["date"] for r in rows]),
                   "spy": [fs.f(r["spy"]) for r in rows], "hyg_ief": [fs.f(r.get("hyg_ief")) for r in rows]})
fl["score"], fl["pct"] = score, pct
fl["dscore20"] = fl.score - fl.score.shift(20)
S = fl.spy.values
N = len(fl)
for h in (20, 60, 120):
    fl[f"fwd{h}"] = (fl.spy.shift(-h) / fl.spy - 1) * 100
for h in (20, 60, 120):
    fl[f"mae{h}"] = [(S[i + 1:i + h + 1].min() / S[i] - 1) * 100 if i < N - h else np.nan for i in range(N)]
fl["drop10"] = fl.mae120 <= -10

# ---------------------------------------------------------------- curve caution
yc = pd.read_csv("yield_curve.csv", parse_dates=["date"])
sp = yc.spread_10_2.values
unin_until, run, unin = -1, 0, np.zeros(len(yc), bool)
for i, v in enumerate(sp):
    if not np.isnan(v) and v < 0:
        run += 1
    else:
        if run >= 60:
            unin_until = i + 250
        run = 0
    unin[i] = i <= unin_until
yc["unin"] = unin
fl = pd.merge_asof(fl.sort_values("date"), yc[["date", "regime", "unin"]].sort_values("date"), on="date")
fl["cred20"] = (fl.hyg_ief / fl.hyg_ief.shift(20) - 1) * 100
fl["C"] = (fl.regime == "BEAR FLATTENER") | fl.unin.fillna(False).astype(bool) | \
          ((fl.regime == "BULL STEEPENER") & (fl.cred20 <= -1.5))
fl["F"] = fl.pct < 20
fl["era"] = fl.date.dt.year.map(lambda y: "pre2010" if y < 2010 else ("2010-17" if y < 2018 else "2018+"))
ok = fl.pct.notna()
P(f"flow window {fl.date[ok].min().date()} .. {fl.date.max().date()}  days {int(ok.sum())}")


def cell(m):
    x = fl[m & fl.fwd120.notna()]
    if not len(x):
        return {"n": 0}
    return dict(n=len(x), fwd20=round(x.fwd20.mean(), 2), med120=round(x.fwd120.median(), 2),
                up120=round(100 * (x.fwd120 > 0).mean(), 1), drop10=round(100 * x.drop10.mean(), 1),
                mae120=round(x.mae120.mean(), 2))


def fc(s):
    return "n=0" if not s["n"] else (f"n={s['n']:5d} fwd20 {s['fwd20']:+5.2f} med120 {s['med120']:+6.2f} up {s['up120']:5.1f}% "
                                     f"drop10 {s['drop10']:5.1f}% MAE120 {s['mae120']:+6.2f}")


P("\n===== A1. Day-level cells: curve caution (C) x flow bottom 20% (F) =====")
OUT["A_cells"] = {}
for e in ("2010+", "2010-17", "2018+"):
    em = ok & (fl.date.dt.year >= 2010) if e == "2010+" else ok & (fl.era == e)
    P(f"--- {e}  on-share C {100*fl.C[em].mean():.1f}%  F {100*fl.F[em].mean():.1f}%  both {100*(fl.C&fl.F)[em].mean():.1f}%  "
      f"corr(C,F) {np.corrcoef(fl.C[em], fl.F[em])[0,1]:.3f}")
    for nm, m in (("all", em), ("C&F", em & fl.C & fl.F), ("C only", em & fl.C & ~fl.F),
                  ("F only", em & ~fl.C & fl.F), ("neither", em & ~fl.C & ~fl.F)):
        s = cell(m)
        OUT["A_cells"][f"{e}|{nm}"] = s
        P(f"  {nm:<8} {fc(s)}")
    a, b = OUT["A_cells"][f"{e}|F only"], OUT["A_cells"][f"{e}|neither"]
    if a["n"] and b["n"]:
        P(f"  -> F-only vs neither drop10 ratio {a['drop10']/b['drop10']:.2f}x")


def overlay(flag, start, end=None):
    m = (fl.date >= start) & ((fl.date < end) if end else True)
    ix = np.where(m.values)[0]
    eq = pk = 1.0
    mdd = 0.0
    on = 0
    for j in ix[1:]:
        r = S[j] / S[j - 1] - 1
        e = 0.5 if flag[j - 1] else 1.0
        on += flag[j - 1]
        eq *= 1 + e * r
        pk = max(pk, eq)
        mdd = min(mdd, eq / pk - 1)
    yrs = (len(ix) - 1) / 252
    return dict(cagr=round(100 * (eq ** (1 / yrs) - 1), 2), mdd=round(100 * mdd, 1), on=round(100 * on / (len(ix) - 1), 1))


P("\n===== A2. Overlays (half exposure while on) =====")
k0 = fl.date[ok].min()
flags = {"always": np.zeros(N, bool), "C": fl.C.values, "F": (fl.F & ok).values,
         "C or F": (fl.C | (fl.F & ok)).values, "C and F": (fl.C & fl.F & ok).values}
OUT["A_overlay"] = {}
for e, a, b in (("2010+", k0, None), ("2010-17", k0, pd.Timestamp("2018-01-01")), ("2018+", pd.Timestamp("2018-01-01"), None)):
    P(f"--- {e}")
    for nm, fg in flags.items():
        r = overlay(fg, a, b)
        OUT["A_overlay"][f"{e}|{nm}"] = r
        P(f"  {nm:<8} CAGR {r['cagr']:6.2f}%  maxDD {r['mdd']:6.1f}%  on {r['on']:5.1f}%")
verdict_A = []
for e in ("2010-17", "2018+"):
    a, b = OUT["A_cells"][f"{e}|F only"], OUT["A_cells"][f"{e}|neither"]
    ratio_ok = a["n"] > 0 and b["drop10"] > 0 and a["drop10"] / b["drop10"] >= 1.5
    c, cf = OUT["A_overlay"][f"{e}|C"], OUT["A_overlay"][f"{e}|C or F"]
    ov_ok = (cf["mdd"] - c["mdd"]) >= 3 and (c["cagr"] - cf["cagr"]) <= 0.5
    verdict_A.append((e, ratio_ok, ov_ok))
P(f"A verdict per era (ratio>=1.5x, overlay bar): {verdict_A}")
OUT["A_verdict"] = verdict_A

# ------------------------------------------------- B. risk-on trigger vs deep-drop switch
P("\n===== B. Drawdown episodes >= 8% from ATH (2010+): Buy1 / deep switch / risk-on trigger =====")


def wilder(c, n=14):
    out = np.full(len(c), np.nan)
    dl = np.diff(c)
    g, l = np.maximum(dl[:n], 0).mean(), np.maximum(-dl[:n], 0).mean()
    out[n] = 100 - 100 / (1 + g / l) if l else 100
    for i in range(n + 1, len(c)):
        x = dl[i - 1]
        g, l = (g * (n - 1) + max(x, 0)) / n, (l * (n - 1) + max(-x, 0)) / n
        out[i] = 100 - 100 / (1 + g / l) if l else 100
    return out


R = wilder(S)
ath = np.maximum.accumulate(S)
eps, i = [], 0
start = int(np.where(fl.date >= k0)[0][0])
i = start
while i < N:
    if S[i] <= 0.92 * ath[i]:
        a = int(np.where(S[:i + 1] == ath[i])[0][-1])
        j = i
        while j < N and S[j] < ath[a]:
            j += 1
        eps.append((a, i, j))
        i = j + 1
    else:
        i += 1
OUT["B"] = []


def fw(k, h):
    return round((S[k + h] / S[k] - 1) * 100, 2) if k is not None and k + h < N else None


def mae(k, h):
    return round((S[k + 1:k + h + 1].min() / S[k] - 1) * 100, 2) if k is not None and k + h < N else None


for a, b1, end in eps:
    seg = range(a, min(end, N))
    low = min(seg, key=lambda k: S[k])
    ios = next((k for k in seg if R[k] < 30), None)
    sw = next((k for k in range(ios, min(end, N)) if S[k] <= S[ios] * 0.95), None) if ios is not None else None
    tr = next((k for k in range(b1, min(end, N)) if S[k] <= 0.92 * ath[a] and k >= 20 and
               not np.isnan(score[k - 20] if score[k - 20] is not None else np.nan) and score[k] is not None
               and score[k] - score[k - 20] >= 0.5), None)
    rec = dict(ath=str(fl.date[a].date()), low=str(fl.date[low].date()), low_dd=round((S[low] / ath[a] - 1) * 100, 1),
               recovered=str(fl.date[end].date()) if end < N else None)
    for nm, k in (("buy1", b1), ("switch", sw), ("riskon", tr)):
        rec[nm] = None if k is None else dict(date=str(fl.date[k].date()), dd=round((S[k] / ath[a] - 1) * 100, 1),
                                              vs_low=round((S[k] / S[low] - 1) * 100, 1), before_low=bool(k < low),
                                              fwd60=fw(k, 60), fwd120=fw(k, 120), mae60=mae(k, 60), pct=None if pct[k] is None else round(pct[k], 1))
    OUT["B"].append(rec)
    P(f"ATH {rec['ath']} low {rec['low']} ({rec['low_dd']}%)")
    for nm in ("buy1", "switch", "riskon"):
        r = rec[nm]
        P(f"   {nm:<7} " + ("-" if r is None else f"{r['date']} dd {r['dd']:+5.1f} vs low {r['vs_low']:+5.1f}% "
                                                  f"{'BEFORE' if r['before_low'] else 'after '} low  fwd60 {r['fwd60']} fwd120 {r['fwd120']} MAE60 {r['mae60']} flowpct {r['pct']}"))

# ------------------------------------------------------------- C. STRONG_BUY filter
P("\n===== C. STRONG_BUY proxies split by flow (deep log 2010+, closes, no GEX) =====")
d = pd.read_csv("deep_history_backtest_log.csv", parse_dates=["date"])
C_ = d.spy_close.values.astype(float)
Nd = len(d)
dl = np.diff(C_)
rs = np.full(Nd, np.nan)
for i in range(14, Nd):
    w = dl[i - 14:i]
    g, l = np.maximum(w, 0).mean(), np.maximum(-w, 0).mean()
    rs[i] = 100.0 if l == 0 else 100 - 100 / (1 + g / l)
d["rsi"] = rs
# outcomes from flow_history SPY so windows resolve past 2026-08-21
d = d.merge(fl[["date", "pct", "dscore20", "fwd20", "mae20", "fwd60"]], on="date", how="left")
d["era"] = d.date.dt.year.map(lambda y: "pre2010" if y < 2010 else ("2010-17" if y < 2018 else "2018+"))
leg = (d.composite_score >= 1) & (d.vix > 17) & d.pct.notna()
PX = {"SB50": leg & (d["skew"] > 138) & (d.rsi < 50), "SBX50": leg & (d.rsi < 50),
      "SB40": leg & (d["skew"] > 138) & (d.rsi < 40), "SBX40": leg & (d.rsi < 40)}
SPL = {"pct<20": d.pct < 20, "pct20-50": (d.pct >= 20) & (d.pct < 50), "pct<50": d.pct < 50, "pct>=50": d.pct >= 50,
       "dscore<0": d.dscore20 < 0, "dscore>=0": d.dscore20 >= 0}


def sc(m):
    x = d[m & d.fwd20.notna()]
    if not len(x):
        return {"n": 0}
    return dict(n=len(x), hit=round(100 * (x.fwd20 > 0).mean(), 1), fwd20=round(x.fwd20.mean(), 2),
                mae20=round(x.mae20.mean(), 2), p5=round(100 * (x.mae20 <= -5).mean(), 1), fwd60=round(x.fwd60.mean(), 2),
                months=int(x.date.dt.to_period("M").nunique()))


def fs_(s):
    return "n=  0" if not s["n"] else (f"n={s['n']:4d} ({s['months']:2d} mo) hit {s['hit']:5.1f}% fwd20 {s['fwd20']:+5.2f} "
                                       f"MAE20 {s['mae20']:+5.2f} P<=-5 {s['p5']:5.1f}% fwd60 {s['fwd60']:+5.2f}")


OUT["C"] = {}
for px, pm in PX.items():
    for e in ("2010-17", "2018+"):
        em = d.era == e
        base = sc(em & d.pct.notna())
        P(f"--- {px} {e}  (base {fs_(base)})")
        P(f"  {'all':<10} {fs_(sc(pm & em))}")
        OUT["C"][f"{px}|{e}|all"] = sc(pm & em)
        for nm, sm in SPL.items():
            s = sc(pm & em & sm)
            OUT["C"][f"{px}|{e}|{nm}"] = s
            P(f"  {nm:<10} {fs_(s)}")

P("\n--- C2. failure cases (SBX40 2010+, fwd20 <= -5) with flow pct / dscore20")
x = d[PX["SBX40"] & (d.date.dt.year >= 2010) & (d.fwd20 <= -5)]
for _, r in x.groupby(x.date.dt.to_period("M")).head(1).iterrows():
    P(f"  {r.date.date()} fwd20 {r.fwd20:+.2f} MAE20 {r.mae20:+.2f} pct {r.pct:.1f} dscore20 {r.dscore20:+.2f}")

P("\n--- C4. (post-hoc robustness) flow-pct threshold sweep and month-block bootstrap of (pct>=T) - (pct<T)")
rng = np.random.default_rng(7)
OUT["C4"] = {}
for px in ("SB50", "SB40", "SBX50", "SBX40"):
    for e in ("2010-17", "2018+"):
        x = d[PX[px] & (d.era == e) & d.fwd20.notna()]
        if len(x) < 20:
            continue
        row = []
        for T in (30, 40, 50, 60, 70):
            hi_, lo_ = x[x.pct >= T], x[x.pct < T]
            if len(hi_) < 5 or len(lo_) < 5:
                row.append(f"T{T}: n/a")
                continue
            row.append(f"T{T}: n{len(hi_)}/{len(lo_)} dfwd {hi_.fwd20.mean()-lo_.fwd20.mean():+.2f} dMAE {hi_.mae20.mean()-lo_.mae20.mean():+.2f} "
                       f"P5 {100*(hi_.mae20<=-5).mean():.0f}/{100*(lo_.mae20<=-5).mean():.0f}%")
        P(f"  {px} {e}: " + " | ".join(row))
        m = x.date.dt.to_period("M")
        months = m.unique()
        bf, bm = [], []
        for _ in range(1000):
            pick = rng.choice(months, len(months))
            y = pd.concat([x[m == k] for k in pick])
            hi_, lo_ = y[y.pct >= 50], y[y.pct < 50]
            if len(hi_) and len(lo_):
                bf.append(hi_.fwd20.mean() - lo_.fwd20.mean()); bm.append(hi_.mae20.mean() - lo_.mae20.mean())
        ci = lambda a: (round(float(np.percentile(a, 2.5)), 2), round(float(np.percentile(a, 97.5)), 2))
        OUT["C4"][f"{px}|{e}"] = dict(dfwd_ci=ci(bf), dmae_ci=ci(bm))
        P(f"     T50 month-bootstrap 95%: dfwd20 {ci(bf)}  dMAE20 {ci(bm)}")

P("\n===== C3. Live signals (signal_performance_log.csv) split by flow =====")
sp_ = pd.read_csv("signal_performance_log.csv", parse_dates=["date"])
sp_ = sp_.merge(fl[["date", "pct", "dscore20"]], on="date", how="left")
OUT["C_live"] = {}
for sig in ("STRONG_BUY", "BUY_WATCH"):
    for h in (10, 20):
        x = sp_[(sp_.regime_signal == sig) & (sp_.horizon_days == h)]
        if not len(x):
            continue
        P(f"--- {sig} {h}d  all n={len(x)} hit {100*(x.return_pct>0).mean():.1f}% avg {x.return_pct.mean():+.2f}")
        for nm, m in (("pct<20", x.pct < 20), ("pct20-50", (x.pct >= 20) & (x.pct < 50)), ("pct>=50", x.pct >= 50),
                      ("dscore<0", x.dscore20 < 0), ("dscore>=0", x.dscore20 >= 0)):
            y = x[m]
            s = dict(n=len(y), hit=round(100 * (y.return_pct > 0).mean(), 1) if len(y) else None,
                     avg=round(y.return_pct.mean(), 2) if len(y) else None)
            OUT["C_live"][f"{sig}|{h}|{nm}"] = s
            P(f"  {nm:<10} n={s['n']:3d} hit {s['hit']}% avg {s['avg']}")
    xs = sp_[(sp_.regime_signal == sig) & (sp_.horizon_days == 20)]
    P(f"  {sig} 20d rows: " + "; ".join(f"{r.date.date()} {r.return_pct:+.2f} pct {r.pct:.0f} d {r.dscore20:+.2f}"
                                       for r in xs.itertuples() if not np.isnan(r.pct)))

P("\n===== Now =====")
P(f"{fl.date.iloc[-1].date()} score {fl.score.iloc[-1]:+.2f} pct {fl.pct.iloc[-1]:.1f} dscore20 {fl.dscore20.iloc[-1]:+.2f} "
  f"curve {fl.regime.iloc[-1]} caution {bool(fl.C.iloc[-1])} SPY {S[-1]:.2f} vs ATH {(S[-1]/ath[-1]-1)*100:+.1f}%")

with open("research/p0g_flow_overlap_results.json", "w") as fh:
    json.dump(OUT, fh, indent=1, default=str)
with open("research/p0g_flow_overlap_output.txt", "w") as fh:
    fh.write("\n".join(L) + "\n")
