"""
P6 (IDEA_BACKLOG, signal accuracy): QQQ lagging SPY over 10 days as an early heads-up.

Hypothesis (flow_extras.py docstring, live 2026): "QQQ lagging SPY led the Nov-5 drop by ~2 weeks";
backlog said ~2.5x base rate live, 2026 only.

Flag L_T(t): 10-day % change of QQQ/SPY <= T  (T in -1.5, -2, -2.5, -3, -4; pre-registered -2 / -3).
Because QQQ has beta > 1 to SPY, QQQ lags mechanically whenever SPY falls. So every result is split:
  calm   = SPY 10d return >= 0 (QQQ lags while the index is flat/up: the "heads-up" case)
  near   = calm AND SPY within 3% of its 60d closing high
  falling= SPY 10d return < 0 (coincident, not a lead)

Outcomes (SPY, closes): fwd10/20/60, MAE10/MAE20 (worst close t+1..t+h vs t),
P(dip>=3% within 10d), P(dip>=5% within 20d). Base = all days with data. By era.
Episode = first fire after > 10 trading days without a fire.

Signal tie-in: deep_history_backtest_log.csv proxies (same as P8):
  SBX40 = composite>=1 & VIX>17 & RSI14<40 (1996+), SB40 = SBX40 & SKEW>138, SBX = RSI<50.
  Kept vs suppressed if L_-2 (any context) were a veto.
"Wait" policy: on a calm-lag episode, compare buying the flag close vs buying the first close
where QQQ/SPY 10d > -1 again (or t+20 if it never recovers), both held to t+60.

Data: flow_history.csv (QQQ from 1999-03-10). Run: python3 research/p6_qqq_lag.py [RUN_DATE]
"""
import sys, json
import numpy as np
import pandas as pd
from collections import OrderedDict

RUN_DATE = sys.argv[1] if len(sys.argv) > 1 else "2026-12-02"
OUT = OrderedDict()
d = pd.read_csv("flow_history.csv", parse_dates=["date"])
d = d[(d.date < RUN_DATE) & d.qqq.notna() & d.spy.notna()].reset_index(drop=True)
S = d.spy.values.astype(float)
N = len(d)
d["qs10"] = (d.qqq / d.spy / (d.qqq / d.spy).shift(10) - 1) * 100
d["spy10"] = (d.spy / d.spy.shift(10) - 1) * 100
d["ddh"] = (d.spy / d.spy.rolling(60, min_periods=1).max() - 1) * 100
d["smh10"] = (d.smh_spy / d.smh_spy.shift(10) - 1) * 100
for h in (10, 20, 60):
    d[f"fwd{h}"] = (d.spy.shift(-h) / d.spy - 1) * 100
for h in (10, 20):
    m = [np.nan] * N
    for i in range(N - h):
        m[i] = (S[i + 1:i + h + 1].min() / S[i] - 1) * 100
    d[f"mae{h}"] = m
d["era"] = d.date.dt.year.map(lambda y: "1999-2009" if y < 2010 else ("2010-17" if y < 2018 else "2018+"))
d["calm"] = d.spy10 >= 0
d["near"] = d.calm & (d.ddh >= -3)
V = d.qs10.notna() & d.fwd20.notna()


def stats(m):
    x = d[m & V]
    if len(x) == 0:
        return {"n": 0}
    r = {"n": int(len(x)),
         "p_dip3_10": round(float((x.mae10 <= -3).mean() * 100), 1),
         "p_dip5_20": round(float((x.mae20 <= -5).mean() * 100), 1),
         "fwd10": round(float(x.fwd10.mean()), 2), "fwd20": round(float(x.fwd20.mean()), 2),
         "hit20": round(float((x.fwd20 > 0).mean() * 100), 1),
         "mae20": round(float(x.mae20.mean()), 2)}
    x60 = x[x.fwd60.notna()]
    r["fwd60"] = round(float(x60.fwd60.mean()), 2) if len(x60) else None
    return r


def episodes(mask, gap=10):
    idx = list(d.index[mask & d.qs10.notna()])
    out, last = [], -10 ** 9
    for i in idx:
        if i - last > gap:
            out.append(i)
        last = i
    return out


def fmt(s):
    if s.get("n", 0) == 0:
        return "n=0"
    return (f"n={s['n']:5d}  dip3/10d {s['p_dip3_10']:5.1f}%  dip5/20d {s['p_dip5_20']:5.1f}%  "
            f"fwd10 {s['fwd10']:+.2f}  fwd20 {s['fwd20']:+.2f} hit {s['hit20']:.1f}%  "
            f"fwd60 {s['fwd60'] if s['fwd60'] is None else format(s['fwd60'], '+.2f')}  MAE20 {s['mae20']:+.2f}")


ERAS = ["1999-2009", "2010-17", "2018+"]
lines = []
P = lines.append
P(f"P6 QQQ-lag study, data {d.date.iloc[0].date()}..{d.date.iloc[-1].date()} (run {RUN_DATE})")
P("\n== 1. Base rates ==")
for e in ["all"] + ERAS:
    me = V if e == "all" else (d.era == e)
    s = stats(me); OUT[f"base_{e}"] = s; P(f"base {e:10s} {fmt(s)}")
    for c in ("calm", "near"):
        s = stats(me & d[c]); OUT[f"base_{c}_{e}"] = s; P(f"  {c:7s} {e:10s} {fmt(s)}")

P("\n== 2. Day level: flag by threshold x context x era ==")
for T in (-1.5, -2, -2.5, -3, -4):
    L = d.qs10 <= T
    for c in ("any", "calm", "near", "falling"):
        cm = {"any": True, "calm": d.calm, "near": d.near, "falling": ~d.calm}[c]
        for e in ["all"] + ERAS:
            me = True if e == "all" else (d.era == e)
            s = stats(L & cm & me); OUT[f"L{T}_{c}_{e}"] = s
            P(f"L<={T:<4} {c:7s} {e:10s} {fmt(s)}")
    P("")

P("== 3. Episode level (first fire, gap>10d), calm and near contexts ==")
for T in (-2, -3):
    for c in ("calm", "near", "any"):
        cm = {"any": pd.Series(True, index=d.index), "calm": d.calm, "near": d.near}[c]
        eps = episodes((d.qs10 <= T) & cm)
        ep = d.loc[eps]
        ep = ep[ep.fwd20.notna()]
        for e in ["all"] + ERAS:
            x = ep if e == "all" else ep[ep.era == e]
            if len(x) == 0:
                continue
            r = {"n": int(len(x)), "p_dip3_10": round(float((x.mae10 <= -3).mean() * 100), 1),
                 "p_dip5_20": round(float((x.mae20 <= -5).mean() * 100), 1),
                 "fwd20": round(float(x.fwd20.mean()), 2), "med20": round(float(x.fwd20.median()), 2),
                 "hit20": round(float((x.fwd20 > 0).mean() * 100), 1), "mae20": round(float(x.mae20.mean()), 2)}
            OUT[f"ep_L{T}_{c}_{e}"] = r
            P(f"EP L<={T} {c:5s} {e:10s} n={r['n']:3d} dip3/10d {r['p_dip3_10']:5.1f}% dip5/20d {r['p_dip5_20']:5.1f}% "
              f"fwd20 {r['fwd20']:+.2f} (med {r['med20']:+.2f}) hit {r['hit20']:.1f}% MAE20 {r['mae20']:+.2f}")
    P("")

P("== 4. Near-high calm-lag episodes L<=-2 (2010+): list ==")
eps = episodes((d.qs10 <= -2) & d.near)
for i in eps:
    r = d.loc[i]
    if r.date.year < 2010:
        continue
    P(f"{r.date.date()} qs10 {r.qs10:+.2f} spy10 {r.spy10:+.2f} smh10 {r.smh10:+.2f} | fwd10 {r.fwd10:+.2f} "
      f"fwd20 {r.fwd20:+.2f} MAE10 {r.mae10:+.2f} MAE20 {r.mae20:+.2f}")

P("\n== 5. Overlap with SMH/SPY10<=-6 (P0 leg), calm context, L<=-2 ==")
for e in ["all"] + ERAS:
    me = True if e == "all" else (d.era == e)
    a = stats((d.qs10 <= -2) & d.calm & (d.smh10 <= -6) & me)
    b = stats((d.qs10 <= -2) & d.calm & ~(d.smh10 <= -6) & d.smh10.notna() & me)
    OUT[f"overlap_smh_{e}"] = a; OUT[f"overlap_nosmh_{e}"] = b
    P(f"{e:10s} with SMH  {fmt(a)}\n{'':10s} QQQ-only  {fmt(b)}")

P("\n== 6. 'Wait for QQQ/SPY 10d > -1' vs buy the flag close (calm episodes, L<=-2), to t+60 ==")
res = []
for i in episodes((d.qs10 <= -2) & d.calm):
    if i + 60 >= N:
        continue
    j = next((k for k in range(i + 1, i + 21) if d.qs10.iloc[k] > -1), i + 20)
    ra = (S[i + 60] / S[i] - 1) * 100
    rw = (S[i + 60] / S[j] - 1) * 100
    ma = (S[i + 1:i + 61].min() / S[i] - 1) * 100
    mw = (S[j + 1:i + 61].min() / S[j] - 1) * 100 if j + 1 <= i + 60 else 0
    res.append((d.era.iloc[i], j - i, ra, rw, ma, mw))
R = pd.DataFrame(res, columns=["era", "lag", "ret_flag", "ret_wait", "mae_flag", "mae_wait"])
for e in ["all"] + ERAS:
    x = R if e == "all" else R[R.era == e]
    r = {"n": int(len(x)), "lag_med": float(x.lag.median()),
         "dret_mean": round(float((x.ret_wait - x.ret_flag).mean()), 2),
         "dret_med": round(float((x.ret_wait - x.ret_flag).median()), 2),
         "dmae_mean": round(float((x.mae_wait - x.mae_flag).mean()), 2),
         "dmae_med": round(float((x.mae_wait - x.mae_flag).median()), 2)}
    OUT[f"wait_{e}"] = r
    P(f"{e:10s} n={r['n']:3d} lag med {r['lag_med']:.0f}d  wait-vs-flag ret {r['dret_mean']:+.2f} (med {r['dret_med']:+.2f})  "
      f"MAE {r['dmae_mean']:+.2f} (med {r['dmae_med']:+.2f})  [+MAE = less drawdown]")

# ------------------------------------------------------------- signal tie-in (deep log)
P("\n== 7. STRONG_BUY proxies: kept vs suppressed by a QQQ-lag veto (qs10<=-2, any context) ==")
g = pd.read_csv("deep_history_backtest_log.csv", parse_dates=["date"])
C = g.spy_close.values.astype(float)
M = len(g)


def calc_rsi(c, period=14):
    gg = np.maximum(np.diff(c), 0); ll = np.maximum(-np.diff(c), 0)
    ag, al = gg[-period:].mean(), ll[-period:].mean()
    return 100.0 if al == 0 else 100 - 100 / (1 + ag / al)


g["rsi"] = [calc_rsi(C[i - 14:i + 1]) if i >= 14 else np.nan for i in range(M)]
g["fwd20"] = (g.spy_close.shift(-20) / g.spy_close - 1) * 100
mm = [np.nan] * M
for i in range(M - 20):
    mm[i] = (C[i + 1:i + 21].min() / C[i] - 1) * 100
g["mae20"] = mm
g = g.merge(d[["date", "qs10", "spy10"]], on="date", how="left")
g["era"] = g.date.dt.year.map(lambda y: "1999-2009" if y < 2010 else ("2010-17" if y < 2018 else "2018+"))
bl = (g.composite_score >= 1) & (g.vix > 17)
PROX = {"SBX": bl & (g.rsi < 50), "SBX40": bl & (g.rsi < 40),
        "SB": bl & (g.rsi < 50) & (g["skew"] > 138), "SB40": bl & (g.rsi < 40) & (g["skew"] > 138)}
for nm, pm in PROX.items():
    for e in ["all"] + ERAS:
        me = pd.Series(True, index=g.index) if e == "all" else (g.era == e)
        base = pm & me & g.qs10.notna() & g.fwd20.notna()
        out = {}
        for lab, mk in (("kept", base & (g.qs10 > -2)), ("supp", base & (g.qs10 <= -2))):
            x = g[mk]
            out[lab] = {"n": int(len(x))} if len(x) == 0 else {
                "n": int(len(x)), "fwd20": round(float(x.fwd20.mean()), 2),
                "hit": round(float((x.fwd20 > 0).mean() * 100), 1), "mae20": round(float(x.mae20.mean()), 2),
                "p_mae3": round(float((x.mae20 <= -3).mean() * 100), 1)}
        OUT[f"veto_{nm}_{e}"] = out
        k, s_ = out["kept"], out["supp"]
        P(f"{nm:6s} {e:10s} kept {k}  |  supp {s_}")

P("\n== 7b. V_QC veto = QQQ/SPY10<=-2 AND HYG/IEF10<=-1 (live separated Jul-2026 wins from Oct-2026 losses) ==")
fh = pd.read_csv("flow_history.csv", parse_dates=["date"])
fh["hi10"] = (fh.hyg_ief / fh.hyg_ief.shift(10) - 1) * 100
g = g.merge(fh[["date", "hi10"]], on="date", how="left")
vqc = (g.qs10 <= -2) & (g.hi10 <= -1)
for nm in ("SBX", "SBX40", "SB40"):
    pm = PROX[nm]
    for e, me in (("2007-09", g.date.dt.year.between(2007, 2009)), ("2010-17", g.era == "2010-17"), ("2018+", g.era == "2018+")):
        b = pm & me & g.hi10.notna() & g.qs10.notna() & g.fwd20.notna()
        row = {}
        for lab, mk in (("kept", b & ~vqc), ("supp", b & vqc)):
            x = g[mk]
            row[lab] = {"n": int(len(x))} if len(x) == 0 else {"n": int(len(x)), "fwd20": round(float(x.fwd20.mean()), 2),
                                                                "mae20": round(float(x.mae20.mean()), 2)}
        OUT[f"vqc_{nm}_{e}"] = row
        P(f"{nm:6s} {e:8s} kept {row['kept']} | supp {row['supp']}")
x = g[PROX["SBX40"] & vqc & g.fwd20.notna()]
cl = x.assign(ym=x.date.dt.strftime("%Y-%m")).groupby("ym").agg(n=("fwd20", "size"), fwd20=("fwd20", "mean"), mae20=("mae20", "mean")).round(2)
P("SBX40 V_QC suppressed fires by month (cluster check):\n" + cl.to_string())
OUT["vqc_SBX40_months"] = {k: v for k, v in cl.to_dict(orient="index").items()}

# ------------------------------------------------------------- live 2026
P("\n== 8. Live 2026 (flow_history) ==")
live = d[d.date >= "2026-03-30"]
lv = live[live.qs10.notna()]
P(f"live days {len(lv)}, with fwd10 {int(lv.mae10.notna().sum())}")
for c in ("any", "calm", "near"):
    cm = {"any": pd.Series(True, index=lv.index), "calm": lv.calm, "near": lv.near}[c]
    for T in (-2, -3):
        x = lv[cm & (lv.qs10 <= T) & lv.mae10.notna()]
        b = lv[cm & lv.mae10.notna()]
        P(f"live {c:5s} L<={T}: n={len(x)} p_dip3_10={((x.mae10 <= -3).mean() * 100 if len(x) else float('nan')):.1f}%  "
          f"(context base n={len(b)} {((b.mae10 <= -3).mean() * 100):.1f}%; all-live base "
          f"{((lv.mae10 <= -3).mean() * 100):.1f}%)  fwd10 {x.fwd10.mean() if len(x) else float('nan'):+.2f}")
P("live L<=-2 fire days:")
for _, r in lv[lv.qs10 <= -2].iterrows():
    P(f"  {r.date.date()} qs10 {r.qs10:+.2f} spy10 {r.spy10:+.2f} ddh {r.ddh:+.2f} fwd10 {r.fwd10:+.2f} "
      f"MAE10 {r.mae10:+.2f}" if not np.isnan(r.fwd10) else
      f"  {r.date.date()} qs10 {r.qs10:+.2f} spy10 {r.spy10:+.2f} ddh {r.ddh:+.2f} (open)")

open("research/p6_qqq_lag_output.txt", "w").write("\n".join(lines) + "\n")
json.dump(OUT, open("research/p6_qqq_lag_results.json", "w"), indent=1, default=float)
print("\n".join(lines))
