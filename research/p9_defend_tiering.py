"""
P9 — tier the stress ("NO RUSH", formerly DEFEND) flags by trigger.

Question (IDEA_BACKLOG P9): backwardation >= 3d (T2) was the most cost-efficient
trigger in P0b, credit5d (T1) the least. Should the flags be tiered:
  T2 / T4  -> de-risk tier (stronger wording, or trim)
  T1 / T3 alone -> no-adds only (or not even that)
and does T1 need a level filter (HYG below its 50d MA)?

Triggers mirror quick_action.py on main as of 2026-12-12 (already 2-day for
credit/flow, 3-day backwardation):
  T1  credit breaking 2d : HYG 5d <= -1.5% today AND yesterday
  T2  backwardation 3d+  : VIX/VIX3M > 1 for >= 3 consecutive closes
  T3  flow red 2d        : (HYG/IEF 10d <= -1% AND def/cyc 10d >= +3%) today AND yesterday
  T4  regime DEFENSIVE/CRISIS (deep log, ends 2026-08-21)
Level filters for T1: HYG < 50d MA (L50), HYG < 200d MA (L200).

Data: flow_history.csv 2007-04-11 .. last row (VIX3M exists from 2006-07).
HYG/SPY are raw closes (no dividend adjustment), same as live gex_log.

Outputs:
  1. day-level fwd 10/20/60, hit, MAE20, P(MAE20<=-5), P(10%+ drop within 60d), by era,
     for each trigger, each trigger ALONE (no other trigger on), and T1 split by level.
  2. episode-level "no adds" test per trigger: buy at the episode start vs wait
     until the trigger clears (common endpoint = clear + 20d).
  3. de-risk overlays: cash (or 50%) only while tier-1 triggers are on, vs B&H.

Run: python3 research/p9_defend_tiering.py   (from repo root)
"""
import json
import numpy as np
import pandas as pd

P = print
OUT = {}

F = pd.read_csv("flow_history.csv")
D = pd.read_csv("deep_history_backtest_log.csv")[["date", "regime_signal"]]
F = F.merge(D, on="date", how="left")
F["hyg_ma50"] = F.hyg.rolling(50).mean()
F["hyg_ma200"] = F.hyg.rolling(200).mean()
F = F[F.date >= "2007-04-11"].reset_index(drop=True)
F["hyg5"] = F.hyg.pct_change(5) * 100
F["hyg_ief10"] = F.hyg_ief.pct_change(10) * 100
F["dc10"] = F.defensive_cyclical.pct_change(10) * 100
bk = (F.vix_vix3m > 1).astype(int)
F["backw_run"] = bk.groupby((bk != bk.shift()).cumsum()).cumsum() * bk
t1raw = F.hyg5 <= -1.5
t3raw = (F.hyg_ief10 <= -1) & (F.dc10 >= 3)
F["T1"] = t1raw & t1raw.shift(1, fill_value=False)
F["T2"] = F.backw_run >= 3
F["T3"] = t3raw & t3raw.shift(1, fill_value=False)
F["T4"] = F.regime_signal.isin(["DEFENSIVE", "CRISIS"])
REG_END = F[F.regime_signal.notna()].index.max()
F["T1_L50"] = F.T1 & (F.hyg < F.hyg_ma50)
F["T1_A50"] = F.T1 & (F.hyg >= F.hyg_ma50)
F["T1_L200"] = F.T1 & (F.hyg < F.hyg_ma200)
F["T1_A200"] = F.T1 & (F.hyg >= F.hyg_ma200)
others = {"T1": ["T2", "T3", "T4"], "T2": ["T1", "T3", "T4"], "T3": ["T1", "T2", "T4"], "T4": ["T1", "T2", "T3"]}
for t, o in others.items():
    F[f"{t}_alone"] = F[t] & ~F[o].any(axis=1)
F["ANY"] = F[["T1", "T2", "T3", "T4"]].any(axis=1)
F["TIER1"] = F[["T2", "T4"]].any(axis=1)          # proposed de-risk tier
F["TIER2_only"] = F[["T1", "T3"]].any(axis=1) & ~F.TIER1
c = F.spy.values
N = len(c)
P(f"rows {N}  {F.date.iloc[0]} .. {F.date.iloc[-1]}; regime (T4) known through {F.date[REG_END]}")

ERAS = {"2007+": (F.date >= "2007").values,
        "2007-09": (F.date < "2010").values,
        "2010-17": ((F.date >= "2010") & (F.date < "2018")).values,
        "2018+": (F.date >= "2018").values}


def stats(mask):
    idx = np.where(mask)[0]
    r = {}
    for h in (10, 20, 60):
        ii = idx[idx + h < N]
        if len(ii) == 0:
            r[h] = None
            continue
        fr = (c[ii + h] / c[ii] - 1) * 100
        r[h] = dict(n=int(len(ii)), hit=round(float((fr > 0).mean() * 100), 1),
                    fwd=round(float(fr.mean()), 2), med=round(float(np.median(fr)), 2))
    ii = idx[idx + 60 < N]
    if len(ii):
        mae20 = np.array([c[i + 1:i + 21].min() / c[i] - 1 for i in ii]) * 100
        mae60 = np.array([c[i + 1:i + 61].min() / c[i] - 1 for i in ii]) * 100
        r["mae20"] = round(float(mae20.mean()), 2)
        r["p_mae20_5"] = round(float((mae20 <= -5).mean() * 100), 1)
        r["p_drop10_60"] = round(float((mae60 <= -10).mean() * 100), 1)
    return r


def episodes(mask, gap=10):
    idx = np.where(mask)[0]
    eps, last = [], -10 ** 9
    for i in idx:
        if i - last > gap:
            eps.append(i)
        last = i
    return eps


def line(name, m, era_mask):
    mm = m & era_mask
    s = stats(mm)
    ne = len(episodes(mm))
    if s.get(20) is None:
        P(f"  {name:12s} days={mm.sum():4d} eps={ne:3d}  (no resolved)")
        return dict(days=int(mm.sum()), eps=ne)
    P(f"  {name:12s} days={mm.sum():4d} eps={ne:3d} | 20d {s[20]['hit']:5.1f}% {s[20]['fwd']:+6.2f} (med {s[20]['med']:+6.2f}) | "
      f"60d {s[60]['hit'] if s.get(60) else float('nan'):5.1f}% {s[60]['fwd'] if s.get(60) else float('nan'):+6.2f} | "
      f"MAE20 {s.get('mae20', float('nan')):+6.2f} P(MAE20<=-5) {s.get('p_mae20_5', float('nan')):5.1f}% "
      f"P(-10% in 60d) {s.get('p_drop10_60', float('nan')):5.1f}%")
    return dict(days=int(mm.sum()), eps=ne, **{str(k): v for k, v in s.items()})


P("\n" + "=" * 110)
P("1. Day-level outcomes by trigger (T4 rows only through the deep-log end)")
P("=" * 110)
OUT["day"] = {}
known = np.arange(N) <= REG_END
for era, em in ERAS.items():
    P(f"\n--- {era} ---")
    OUT["day"][era] = {}
    for name in ["base", "T1", "T1_L50", "T1_A50", "T1_L200", "T1_A200", "T2", "T3", "T4",
                 "T1_alone", "T2_alone", "T3_alone", "T4_alone", "ANY", "TIER1", "TIER2_only"]:
        m = np.ones(N, bool) if name == "base" else F[name].values
        if name in ("T4", "T4_alone", "TIER1", "TIER2_only", "ANY", "T1_alone", "T2_alone", "T3_alone"):
            m = m & known  # 'alone'/tier definitions need T4 to be known
        OUT["day"][era][name] = line(name, m, em)

P("\n" + "=" * 110)
P("2. 'No adds' test per trigger: buy at episode start vs wait for the trigger to clear")
P("   episode = run of trigger-ON days (runs <= 5d apart merged). early = start close; late = first close after")
P("   the run ends. Common endpoint = clear + 20. MAE = worst close entry..endpoint.")
P("=" * 110)
OUT["wait"] = {}


def runs(mask, merge=5):
    idx = np.where(mask)[0]
    if len(idx) == 0:
        return []
    out, s, e = [], idx[0], idx[0]
    for i in idx[1:]:
        if i - e <= merge:
            e = i
        else:
            out.append((s, e + 1))
            s = e = i
    out.append((s, e + 1))
    return out  # (start, first clear day)


for name in ["T1", "T1_L50", "T1_A50", "T2", "T3", "T4", "T1_alone", "T3_alone", "TIER1", "TIER2_only"]:
    m = F[name].values.copy()
    if name in ("T4", "T1_alone", "T3_alone", "TIER1", "TIER2_only"):
        m = m & known
    for era, lo, hi in [("2007+", "2007", "2099"), ("2007-09", "2007", "2010"), ("2010-17", "2010", "2018"), ("2018+", "2018", "2099")]:
        rec = []
        for s, e in runs(m):
            end = e + 20
            if end >= N or not (lo <= F.date[s] < hi):
                continue
            rec.append((c[end] / c[s] - 1, c[end] / c[e] - 1, c[s + 1:end + 1].min() / c[s] - 1,
                        c[e + 1:end + 1].min() / c[e] - 1, c[e] / c[s] - 1, e - s, F.date[s]))
        if not rec:
            continue
        a = np.array([r[:6] for r in rec], float) * np.array([100, 100, 100, 100, 100, 1])
        r = dict(n=len(a), early=round(a[:, 0].mean(), 2), late=round(a[:, 1].mean(), 2),
                 early_med=round(float(np.median(a[:, 0])), 2), late_med=round(float(np.median(a[:, 1])), 2),
                 mae_early=round(a[:, 2].mean(), 2), mae_late=round(a[:, 3].mean(), 2),
                 p5_early=round(float((a[:, 2] <= -5).mean() * 100), 1), p5_late=round(float((a[:, 3] <= -5).mean() * 100), 1),
                 p10_early=round(float((a[:, 2] <= -10).mean() * 100), 1), p10_late=round(float((a[:, 3] <= -10).mean() * 100), 1),
                 gap=round(a[:, 4].mean(), 2), gap_med=round(float(np.median(a[:, 4])), 2),
                 late_better=round(float((a[:, 1] > a[:, 0]).mean() * 100), 1), days_med=float(np.median(a[:, 5])))
        OUT["wait"][f"{name}_{era}"] = r
        P(f"  {name:10s} {era:7s} eps={r['n']:3d} run med {r['days_med']:3.0f}d | ret early {r['early']:+6.2f} (med {r['early_med']:+6.2f}) "
          f"late {r['late']:+6.2f} (med {r['late_med']:+6.2f}) | late entry vs early {r['gap']:+6.2f} (med {r['gap_med']:+6.2f}) | "
          f"MAE {r['mae_early']:+6.2f} -> {r['mae_late']:+6.2f} | P(MAE<=-5) {r['p5_early']:5.1f} -> {r['p5_late']:5.1f} | "
          f"P(MAE<=-10) {r['p10_early']:5.1f} -> {r['p10_late']:5.1f} | late better {r['late_better']:5.1f}%")
        if era == "2007+" and name in ("T1_A50", "T3_alone", "T1_alone", "TIER2_only"):
            worst = sorted(rec, key=lambda x: x[2])[:4]
            best = sorted(rec, key=lambda x: -x[0])[:3]
            P("      worst early MAE: " + "; ".join(f"{w[6]} ret {w[0]*100:+.1f} MAE {w[2]*100:+.1f}" for w in worst))
            P("      best early ret : " + "; ".join(f"{w[6]} ret {w[0]*100:+.1f} MAE {w[2]*100:+.1f}" for w in best))

P("\n" + "=" * 110)
P("3. De-risk overlays (decided at close t, applied to day t+1; no costs, no cash yield, price-only SPY)")
P("   Through the deep-log end when T4 is used; otherwise through the last flow_history row.")
P("=" * 110)


def overlay(cc, expo_flag, w_out):
    r = np.diff(cc) / cc[:-1]
    expo = np.where(expo_flag[:-1], 1 - w_out, 1.0)
    s = r * expo
    eb, es = np.cumprod(1 + r), np.cumprod(1 + s)
    yrs = len(r) / 252
    mdd = lambda e: float((e / np.maximum.accumulate(e) - 1).min() * 100)
    sw = int(np.abs(np.diff(expo_flag.astype(int))).sum())
    return dict(out=round(float(expo_flag[:-1].mean() * 100), 1), sw_yr=round(sw / yrs, 1),
                cagr_bh=round(float(eb[-1] ** (1 / yrs) - 1) * 100, 2), cagr=round(float(es[-1] ** (1 / yrs) - 1) * 100, 2),
                mdd_bh=round(mdd(eb), 1), mdd=round(mdd(es), 1))


OUT["overlay"] = []
for lab, col, lim in [("T2", "T2", N), ("T4", "T4", REG_END + 1), ("T2|T4", "TIER1", REG_END + 1),
                      ("T1", "T1", N), ("T1_L50", "T1_L50", N), ("T3", "T3", N), ("ANY", "ANY", REG_END + 1)]:
    for w in (1.0, 0.5):
        for era, lo, hi in [("2007+", "2007", "2099"), ("2007-09", "2007", "2010"), ("2010-17", "2010", "2018"), ("2018+", "2018", "2099")]:
            sel = ((F.date[:lim] >= lo) & (F.date[:lim] < hi)).values
            o = overlay(c[:lim][sel], F[col].values[:lim][sel], w)
            o.update(label=lab, w_out=w, era=era)
            OUT["overlay"].append(o)
            P(f"  {lab:7s} cut {int(w*100):3d}% {era:7s} out {o['out']:5.1f}% sw/yr {o['sw_yr']:5.1f} | "
              f"CAGR {o['cagr_bh']:+6.2f} -> {o['cagr']:+6.2f} | MDD {o['mdd_bh']:6.1f} -> {o['mdd']:6.1f}")

P("\n" + "=" * 110)
P("4. Episode list: T2 (backwardation 3d+) episodes since 2007 and T1 above-50dMA episodes")
P("=" * 110)
for name in ["T2", "T1_A50", "T1_L50"]:
    P(f"\n{name}: start, SPY, fwd20, fwd60, MAE20, MAE60, also-on")
    lst = []
    for i in episodes(F[name].values):
        f20 = (c[i + 20] / c[i] - 1) * 100 if i + 20 < N else np.nan
        f60 = (c[i + 60] / c[i] - 1) * 100 if i + 60 < N else np.nan
        m20 = (c[i + 1:min(i + 21, N)].min() / c[i] - 1) * 100 if i + 1 < N else np.nan
        m60 = (c[i + 1:min(i + 61, N)].min() / c[i] - 1) * 100 if i + 1 < N else np.nan
        on = ",".join(t for t in ("T1", "T2", "T3", "T4") if t != name[:2] and F[t].iloc[i])
        lst.append(dict(date=F.date[i], spy=float(c[i]), f20=f20, f60=f60, m20=m20, m60=m60, on=on))
        P(f"  {F.date[i]} {c[i]:8.2f} {f20:+7.2f} {f60:+7.2f} {m20:+7.2f} {m60:+7.2f} {on}")
    OUT[f"episodes_{name}"] = lst

P("\nLive (2026-03-30+) trigger days in flow_history:")
lv = F[(F.date >= "2026-03-30") & F[["T1", "T2", "T3"]].any(axis=1)]
P(lv[["date", "spy", "T1", "T2", "T3", "hyg5", "hyg_ief10", "dc10", "backw_run"]].round(2).to_string(index=False))

with open("research/p9_defend_tiering_results.json", "w") as fh:
    json.dump(OUT, fh, indent=1, default=str)
