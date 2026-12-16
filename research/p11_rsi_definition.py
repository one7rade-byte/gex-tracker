"""
P11 (IDEA_BACKLOG): which RSI14 should gate STRONG_BUY - the simple-average one
(gex_tracker.fetch_spy_technicals, used by regime_analyzer, P8c, P10) or the
Wilder-smoothed one (quick_action._rsi)?

Fixed before running:
  * proxies, episodes and forward windows identical to P8(c):
    SB = composite>=1 & VIX>17 & SKEW>138 (no GEX leg); SBX = same without SKEW.
  * Wilder is less dispersed than SMA, so "<40" is not the same cut. Two Wilder cuts:
    raw 40 / 50 and FREQUENCY-MATCHED (threshold whose all-days percentile over the
    full sample equals SMA 40 / 50). Matching uses RSI only, never returns.
  * PASS to switch needs: Wilder cut >= SMA cut on fwd20 AND MAE20 in all SBX eras and
    SB 2018+, and not worse within episodes. Otherwise: label only.
Closes only. Run from repo root: python3 research/p11_rsi_definition.py
"""
import json
import numpy as np
import pandas as pd

d = pd.read_csv("deep_history_backtest_log.csv", parse_dates=["date"])
C = d.spy_close.values.astype(float)
N = len(d)
OUT, lines = {}, []


def P(s=""):
    lines.append(s)


def sma_rsi(c, n=14):
    out = np.full(len(c), np.nan)
    dl = np.diff(c)
    for i in range(n, len(c)):
        w = dl[i - n:i]
        g, l = np.maximum(w, 0).mean(), np.maximum(-w, 0).mean()
        out[i] = 100.0 if l == 0 else 100 - 100 / (1 + g / l)
    return out


def wilder_rsi(c, n=14):  # replica of quick_action._rsi
    out = np.full(len(c), np.nan)
    dl = np.diff(c)
    g, l = np.maximum(dl[:n], 0).mean(), np.maximum(-dl[:n], 0).mean()
    out[n] = 100 - 100 / (1 + g / l) if l else 100
    for i in range(n + 1, len(c)):
        x = dl[i - 1]
        g, l = (g * (n - 1) + max(x, 0)) / n, (l * (n - 1) + max(-x, 0)) / n
        out[i] = 100 - 100 / (1 + g / l) if l else 100
    return out


d["S"], d["W"] = sma_rsi(C), wilder_rsi(C)
d["ret1"] = d.spy_close.pct_change() * 100
for h in (20, 60):
    d[f"fwd{h}"] = (d.spy_close.shift(-h) / d.spy_close - 1) * 100
d["mae20"] = [(C[i + 1:i + 21].min() / C[i] - 1) * 100 if i < N - 20 else np.nan for i in range(N)]
d["era"] = d.date.dt.year.map(lambda y: "pre2010" if y < 2010 else ("2010-17" if y < 2018 else "2018+"))
ok = d.W.notna() & (d.index >= 100)  # Wilder warm-up

# ------------------------------------------------------------- 1. how they differ
v = d[ok]
W40 = float(np.quantile(v.W, (v.S < 40).mean()))
W50 = float(np.quantile(v.W, (v.S < 50).mean()))
W30 = float(np.quantile(v.W, (v.S < 30).mean()))
P("===== 1. Definitions =====")
P(f"days {len(v)}  corr {v.S.corr(v.W):.3f}  std SMA {v.S.std():.1f} Wilder {v.W.std():.1f}  "
  f"|S-W| median {(v.S-v.W).abs().median():.1f} p90 {(v.S-v.W).abs().quantile(.9):.1f} max {(v.S-v.W).abs().max():.1f}; "
  f">=15pt {100*((v.S-v.W).abs()>=15).mean():.1f}% of days, >=20pt {100*((v.S-v.W).abs()>=20).mean():.1f}%")
for t in (30, 40, 50):
    P(f"  share of days < {t}: SMA {100*(v.S<t).mean():.1f}%  Wilder {100*(v.W<t).mean():.1f}%")
P(f"  frequency-matched Wilder thresholds: SMA30 ~ W{W30:.1f}, SMA40 ~ W{W40:.1f}, SMA50 ~ W{W50:.1f}")
ds, dw = v.S.diff().abs(), v.W.diff().abs()
quiet = v.ret1.abs() < 0.5
P(f"  quiet days (|SPY 1d| < 0.5%): {int(quiet.sum())}; RSI moved >= 10 pts on: SMA {100*(ds[quiet]>=10).mean():.1f}%  Wilder {100*(dw[quiet]>=10).mean():.1f}%")
wrong_s = (np.sign(v.S.diff()) * np.sign(v.ret1) < 0)
wrong_w = (np.sign(v.W.diff()) * np.sign(v.ret1) < 0)
P(f"  RSI moved against that day's price: SMA {100*wrong_s.mean():.1f}%  Wilder {100*wrong_w.mean():.1f}%")
OUT["matched"] = dict(W30=round(W30, 2), W40=round(W40, 2), W50=round(W50, 2))

leg = ok & (d.composite_score >= 1) & (d.vix > 17)
PX = {"SB": leg & (d["skew"] > 138), "SBX": leg}


def st(m):
    x = d[m & d.fwd20.notna()]
    if not len(x):
        return None
    return dict(n=len(x), hit=round(100 * (x.fwd20 > 0).mean(), 1), fwd20=round(x.fwd20.mean(), 2),
                med=round(x.fwd20.median(), 2), fwd60=round(x.fwd60.mean(), 2), mae=round(x.mae20.mean(), 2),
                p3=round(100 * (x.mae20 <= -3).mean(), 1), p5=round(100 * (x.mae20 <= -5).mean(), 1),
                worst=round(x.mae20.min(), 1))


def f(s):
    return "n=   0" if s is None else (f"n={s['n']:4d} hit {s['hit']:5.1f}% fwd20 {s['fwd20']:+6.2f} med {s['med']:+6.2f} "
            f"fwd60 {s['fwd60']:+6.2f} MAE20 {s['mae']:+6.2f} P<=-3 {s['p3']:5.1f}% P<=-5 {s['p5']:5.1f}% worst {s['worst']:+.1f}")


ERAS = {"SB": ["2010-17", "2018+"], "SBX": ["pre2010", "2010-17", "2018+"]}
CUTS = [("SMA<50 (live)", d.S < 50), ("W<50", d.W < 50), (f"W<{W50:.1f} (matched)", d.W < W50),
        ("SMA<40 (PR9)", d.S < 40), ("W<40", d.W < 40), (f"W<{W40:.1f} (matched)", d.W < W40)]
P("\n===== 2. Gate by definition =====")
OUT["gate"] = {}
for px in PX:
    for e in ERAS[px]:
        em = d.era == e
        P(f"--- {px} {e}   base {f(st(ok & em))}")
        for nm, c in CUTS:
            s = st(PX[px] & em & c)
            OUT["gate"][f"{px}|{e}|{nm}"] = s
            yrs = len(d[em]) / 252
            P(f"  {nm:<20} {f(s)}  ({0 if s is None else s['n']/yrs:.1f}/yr)")

# --------------------------------------------- 3. who is right when they disagree
P("\n===== 3. Disagreement days (SMA<40 vs matched Wilder), and raw W<40 =====")
OUT["disagree"] = {}
for px in PX:
    for e in ERAS[px] + ["all"]:
        em = ok if e == "all" else (d.era == e)
        P(f"--- {px} {e}")
        for nm, m in ((f"both (<40 & W<{W40:.1f})", (d.S < 40) & (d.W < W40)),
                      ("SMA only", (d.S < 40) & (d.W >= W40)),
                      ("Wilder only", (d.S >= 40) & (d.W < W40)),
                      ("SMA<50, neither", (d.S >= 40) & (d.S < 50) & (d.W >= W40)),
                      ("raw: SMA<40 & W>=40", (d.S < 40) & (d.W >= 40))):
            s = st(PX[px] & em & m)
            OUT["disagree"][f"{px}|{e}|{nm}"] = s
            P(f"  {nm:<24} {f(s)}")


# ----------------------------------------------------------- 4. within episodes
def episodes(fire, gap=10):
    ep, cur, last = np.full(N, -1), -1, None
    for i in np.where(fire)[0]:
        if last is None or i - last > gap:
            cur += 1
        last, ep[i] = i, cur
    return ep


P("\n===== 4. Episode level (union of SMA<50 and matched W<50 fires; gap 10d) =====")
OUT["episodes"] = {}
rng = np.random.default_rng(11)
for px in PX:
    d["ep"] = episodes((PX[px] & ((d.S < 50) | (d.W < W50)) & d.fwd20.notna()).values)
    for e in ERAS[px]:
        x = d[(d.ep >= 0) & (d.era == e)]
        rec = {}
        for nm, col, t in (("SMA<40", "S", 40), (f"W<{W40:.1f}", "W", W40), ("W<40", "W", 40)):
            win = tot = 0
            first, fm = [], []
            for _, g in x.groupby("ep"):
                k, s = g[g[col] < t], g[g[col] >= t]
                if len(k):
                    first.append(k.fwd20.iloc[0]); fm.append(k.mae20.iloc[0])
                if len(k) and len(s):
                    tot += 1; win += k.fwd20.mean() > s.fwd20.mean()
            rec[nm] = dict(reach=len(first), within=f"{win}/{tot}", first_fwd20=round(float(np.mean(first)), 2) if first else None,
                           first_hit=round(100 * float(np.mean(np.array(first) > 0)), 1) if first else None,
                           first_mae=round(float(np.mean(fm)), 2) if first else None)
        # paired: first fire under SMA<40 vs first under matched Wilder, same episode
        both, so, wo = [], [], []
        for _, g in x.groupby("ep"):
            a, b = g[g.S < 40], g[g.W < W40]
            if len(a) and len(b):
                both.append((a.fwd20.iloc[0], b.fwd20.iloc[0], a.mae20.iloc[0], b.mae20.iloc[0], a.index[0], b.index[0]))
            elif len(a): so.append((str(a.date.iloc[0].date()), round(a.fwd20.iloc[0], 2), round(a.mae20.iloc[0], 2)))
            elif len(b): wo.append((str(b.date.iloc[0].date()), round(b.fwd20.iloc[0], 2), round(b.mae20.iloc[0], 2)))
        P(f"--- {px} {e}: episodes {x.ep.nunique()}")
        for k, r in rec.items():
            P(f"  {k:<8} reach {r['reach']:3d}  beats rest of same episode {r['within']:>6}  first fire fwd20 {r['first_fwd20']} hit {r['first_hit']}% MAE {r['first_mae']}")
        if both:
            B = np.array(both)
            diff = B[:, 1] - B[:, 0]
            bs = [rng.choice(diff, len(diff)).mean() for _ in range(5000)]
            same = int((B[:, 4] == B[:, 5]).sum())
            P(f"  paired first fires n={len(B)} (same day {same}, Wilder earlier {int((B[:,5]<B[:,4]).sum())}, later {int((B[:,5]>B[:,4]).sum())}): "
              f"Wilder-SMA fwd20 {diff.mean():+.2f} [95% boot {np.quantile(bs,.025):+.2f},{np.quantile(bs,.975):+.2f}], MAE {(B[:,3]-B[:,2]).mean():+.2f}")
            rec["paired"] = dict(n=len(B), same=same, dret=round(float(diff.mean()), 2), dmae=round(float((B[:, 3] - B[:, 2]).mean()), 2),
                                 ci=[round(float(np.quantile(bs, q)), 2) for q in (.025, .975)])
        P(f"  SMA-only episodes {so}")
        P(f"  Wilder-only episodes {wo}")
        rec["sma_only"], rec["wilder_only"] = so, wo
        OUT["episodes"][f"{px}|{e}"] = rec

# ---------------------------------------------------- 5. roll-off artifact days
P("\n===== 5. Window roll-off: SMA gate flips on a quiet day =====")
P("  |SPY 1d| < 0.5%, SMA RSI crosses the line while Wilder moves < 3 pts (SBX leg on)")
pS = d.S.shift(1)
q = leg & (d.ret1.abs() < 0.5) & (d.W.diff().abs() < 3)
OUT["rolloff"] = {}
for t in (40, 50):
    up, dn = q & (pS < t) & (d.S >= t), q & (pS >= t) & (d.S < t)
    allx = leg & (((pS < t) & (d.S >= t)) | ((pS >= t) & (d.S < t)))
    P(f"  line {t}: crossings {int(allx.sum())}, quiet-day {int((up|dn).sum())} ({100*(up|dn).sum()/allx.sum():.0f}%)")
    for nm, m in (("switched OFF", up), ("switched ON", dn), ("ON, all others", leg & (pS >= t) & (d.S < t) & ~q)):
        s = st(m); OUT["rolloff"][f"{t}|{nm}"] = s
        P(f"    {nm:<16} {f(s)}")

# --------------------------------------------------- 6. threshold neighbours
P("\n===== 6. Threshold neighbours (fwd20 / MAE20 / n) =====")
OUT["neigh"] = {}
for px in PX:
    for e in ERAS[px]:
        em = d.era == e
        for col, ts in (("S", (30, 35, 40, 45, 50)), ("W", (35, 37.5, 40, W40, 45, 47.5, 50))):
            r = []
            for t in ts:
                s = st(PX[px] & em & (d[col] < t))
                r.append(f"<{t:.1f} {s['fwd20']:+.2f}/{s['mae']:+.2f}/{s['n']}" if s else f"<{t:.1f} -")
            OUT["neigh"][f"{px}|{e}|{col}"] = r
            P(f"  {px} {e:<8} {'SMA   ' if col=='S' else 'Wilder'} " + "  ".join(r))

# ------------------------------------------------------------------ 7. live replay
P("\n===== 7. Live replay (regime_log legs; RSI from flow_history closes 1999+) =====")
fl = pd.read_csv("flow_history.csv", parse_dates=["date"])[["date", "spy"]].dropna().reset_index(drop=True)
fl["S"], fl["W"] = sma_rsi(fl.spy.values), wilder_rsi(fl.spy.values)
last = fl.date.iloc[-1]
fl["todate"] = None
rl = pd.read_csv("regime_log.csv", parse_dates=["date"]).groupby("date").last().reset_index()
L = fl.merge(rl, on="date", how="left")
c = L.spy.values
END = len(L) - 1 if str(last.date()) != "2026-12-16" else len(L) - 2  # 12-16 is an intraday pull
P(f"  last full close used {L.date[END].date()} {c[END]:.2f}")
core = (L.composite_score >= 1) & (L.gex_b < -10) & (L["skew"] > 138) & (L.vix > 17)
P(f"  median |regime_log spy_rsi - SMA from closes| {(L.spy_rsi-L.S).abs().median():.2f} (n={int(L.spy_rsi.notna().sum())})")
rows = []
for i in np.where((core & ((L.spy_rsi < 50) | (L.W < W50))).values | (L.regime_signal == "STRONG_BUY").values)[0]:
    if i >= END:
        continue
    j = min(i + 20, END)
    rows.append(dict(date=str(L.date[i].date()), sig=L.regime_signal[i], spy=round(c[i], 2), comp=L.composite_score[i],
                     gex=L.gex_b[i], skew=L["skew"][i], sma=round(L.spy_rsi[i], 1), wil=round(L.W[i], 1),
                     fwd20=round((c[i + 20] / c[i] - 1) * 100, 2) if i + 20 <= END else None,
                     mae=round((c[i + 1:j + 1].min() / c[i] - 1) * 100, 2), todate=round((c[END] / c[i] - 1) * 100, 2)))
R = pd.DataFrame(rows)
for r in rows:
    P("  " + "  ".join(f"{k} {v}" for k, v in r.items()))
OUT["live"] = rows
P("  resolved 20d, signal legs on:")
res = R[R.fwd20.notna()]
res = res.assign(fwd20=res.fwd20.astype(float))
for nm, m in (("SMA<50 (live rule)", res.sma < 50), ("SMA<40 (PR9)", res.sma < 40), ("W<50", res.wil < 50), (f"W<{W50:.1f}", res.wil < W50),
              (f"W<{W40:.1f}", res.wil < W40), ("W<40", res.wil < 40),
              ("SMA 40-50", (res.sma >= 40) & (res.sma < 50)), (f"W {W40:.1f}-{W50:.1f}", (res.wil >= W40) & (res.wil < W50))):
    x = res[m]
    P(f"    {nm:<20} n={len(x):2d}" + (f" hit {100*(x.fwd20>0).mean():5.1f}% avg {x.fwd20.mean():+.2f} MAE {x.mae.mean():+.2f} worst {x.fwd20.min():+.2f}" if len(x) else ""))
P("  live days with |SMA-Wilder| >= 15: " + ", ".join(f"{a.date()} {s:.0f}/{w:.0f}" for a, s, w in
  L[L.spy_rsi.notna() & ((L.S - L.W).abs() >= 15)][["date", "S", "W"]].itertuples(index=False)))
P("  last 10 sessions SMA/Wilder: " + ", ".join(f"{a.date()} {s:.1f}/{w:.1f}" for a, s, w in L[["date", "S", "W"]].tail(10).itertuples(index=False)))

# ------------------------------------------- 8. follow-ups (POST-HOC, after seeing 2-7)
P("\n===== 8. POST-HOC follow-ups =====")
S35 = float(np.quantile(v.S, (v.W < 40).mean()))
P(f"  (a) is raw W<40 just a tighter cut? SMA threshold with the same all-days frequency as W<40: {S35:.1f}")
OUT["posthoc"] = {"S_match_W40": round(S35, 2)}
for px in PX:
    for e in ERAS[px]:
        em = d.era == e
        for nm, c in ((f"SMA<{S35:.1f}", d.S < S35), ("W<40", d.W < 40)):
            s = st(PX[px] & em & c); OUT["posthoc"][f"{px}|{e}|{nm}"] = s
            P(f"    {px} {e:<8} {nm:<9} {f(s)}")
P("  (b) BOTH must agree, neighbours (SMA<a & Wilder<b) vs SMA<a alone")
for a, b in ((40, 42), (40, W40), (40, 46), (37.5, W40), (42.5, W40), (45, 45)):
    for px in PX:
        for e in ERAS[px][-3:]:
            if (px, e) == ("SB", "2010-17"):
                continue
            em = d.era == e
            x, y, z = st(PX[px] & em & (d.S < a)), st(PX[px] & em & (d.S < a) & (d.W < b)), st(PX[px] & em & (d.S < a) & (d.W >= b))
            zz = f"dropped n={z['n']} hit {z['hit']} {z['fwd20']:+.2f}/{z['mae']:+.2f}" if z else "dropped n=0"
            P(f"    S<{a} W<{b:.1f} {px} {e:<8} alone {x['fwd20']:+.2f}/{x['mae']:+.2f} n={x['n']}  both {y['fwd20']:+.2f}/{y['mae']:+.2f} n={y['n']}  {zz}")
P("  (c) cluster (episode) bootstrap of BOTH minus SMA-only mean fwd20 / MAE20, SMA<40 fires")
for px in PX:
    ee = episodes((PX[px] & (d.S < 40) & d.fwd20.notna()).values)
    for e in ERAS[px] + ["all"]:
        em = ok if e == "all" else (d.era == e)
        x = d[(ee >= 0) & em].assign(g=ee[(ee >= 0) & em.values])
        a = (x.W < W40)
        if a.all() or not a.any():
            continue
        gs = [g for _, g in x.groupby("g")]
        r = []
        for _ in range(3000):
            y = pd.concat([gs[i] for i in rng.integers(0, len(gs), len(gs))])
            k = y.W < W40
            if k.any() and not k.all():
                r.append((y.fwd20[k].mean() - y.fwd20[~k].mean(), y.mae20[k].mean() - y.mae20[~k].mean()))
        r = np.array(r)
        P(f"    {px} {e:<8} episodes {len(gs)} (with an SMA-only day {sum((g.W >= W40).any() for g in gs)}): fwd20 {x.fwd20[a].mean()-x.fwd20[~a].mean():+.2f} "
          f"[{np.quantile(r[:,0],.025):+.2f},{np.quantile(r[:,0],.975):+.2f}]  MAE {x.mae20[a].mean()-x.mae20[~a].mean():+.2f} [{np.quantile(r[:,1],.025):+.2f},{np.quantile(r[:,1],.975):+.2f}]")
P("  (d) roll-off 'switched ON' at 40, by era")
for e in ERAS["SBX"]:
    P(f"    {e:<8} roll-off ON {f(st(leg & (pS >= 40) & (d.S < 40) & q & (d.era == e)))}")
    P(f"    {e:<8} other ON    {f(st(leg & (pS >= 40) & (d.S < 40) & ~q & (d.era == e)))}")
x = res[(res.sma < 40) & (res.wil < W40)]; y = res[(res.sma < 40) & (res.wil >= W40)]
P(f"  (e) live, resolved: both n={len(x)} hit {100*(x.fwd20>0).mean():.1f}% avg {x.fwd20.mean():+.2f} MAE {x.mae.mean():+.2f} | SMA-only n={len(y)} hit {100*(y.fwd20>0).mean():.1f}% avg {y.fwd20.mean():+.2f} MAE {y.mae.mean():+.2f}: {list(y.date)}")
P("  (f) worst fires, matched Wilder vs SMA<40, SBX 2018+ (one per episode):")
for nm, c in (("SMA<40", d.S < 40), ("Wilder", d.W < W40)):
    ee = episodes((PX["SBX"] & c & d.fwd20.notna()).values)
    g = d[(ee >= 0) & (d.era == "2018+")].assign(g=ee[(ee >= 0) & (d.era == "2018+").values])
    g = g.loc[g.groupby("g").fwd20.idxmin()].nsmallest(5, "fwd20")
    P(f"    {nm}: " + "; ".join(f"{r.date.date()} S{r.S:.0f}/W{r.W:.0f} {r.fwd20:+.1f} MAE {r.mae20:+.1f}" for r in g.itertuples()))

txt = "\n".join(lines) + "\n"
open("research/p11_rsi_definition_output.txt", "w").write(txt)
json.dump(OUT, open("research/p11_rsi_definition_results.json", "w"), indent=1, default=lambda o: o.item() if hasattr(o, "item") else str(o))
print(txt)
