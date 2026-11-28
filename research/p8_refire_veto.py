"""
P8 (IDEA_BACKLOG, signal accuracy): STRONG_BUY re-fire / "early, not confirmed" problem.

Four candidate refinements of STRONG_BUY, each measured on BOTH sides
(what the kept fires do vs what the suppressed fires would have done):

  (a) REFIRE-BELOW veto: suppress a fire when the proxy already fired on >=3 of
      the prior 10 trading days AND close < the episode's first-fire close.
  (b) Whale-flow veto (flow_history.csv, 10d % change of the ratio):
        V_R    rotation R: SMH/SPY10 <= -6 AND RSP/SPY10 >= +2.5   (P0 definition)
        V_OR   SMH/SPY10 <= -6 OR defensive/cyclical10 >= +3
        V_RC   R AND HYG/IEF10 <= -1                               (P0 suggestion)
        V_C    HYG/IEF10 <= -1 alone                               (credit selling)
  (c) RSI14 < 40 instead of < 50.
  (d) Invalidation: once an episode's first fire closes <= -5% below the
      first-fire close within 20 trading days (or <= -3% on a day with
      composite < 1), suppress every later fire of that episode whose close is
      below the first-fire close. Episode ends when the raw proxy has a >10-day gap.

Data: deep_history_backtest_log.csv (1995-10-17 .. 2026-08-21), closes only.
  SB  = composite>=1 & RSI14<50 & SKEW>138 & VIX>17 (P1/P2/P3 proxy; no GEX leg; fires 2010+)
  SBX = same without SKEW (1996+) -> by-era check incl. pre-2010
Forward: fwd20/fwd60 close-to-close; MAE20 = worst close t+1..t+20 vs entry.
Flow vetoes need SMH+RSP (2003-05+) and HYG+IEF (2007-04+); days without the data are
never vetoed (reported).

Live: regime_log.csv STRONG_BUY days with SPY closes from gex_log.csv, legs from the
live columns (spy_rsi, composite_score), flow from flow_history.csv.

Run from repo root: python3 research/p8_refire_veto.py
"""
import json
import numpy as np
import pandas as pd
from collections import OrderedDict

OUT = OrderedDict()

# ---------------------------------------------------------------- deep data
d = pd.read_csv("deep_history_backtest_log.csv", parse_dates=["date"])
C = d.spy_close.values.astype(float)
N = len(d)


def calc_rsi(c, period=14):  # replica of deep_history_backtest.calc_rsi (simple-average RSI)
    g = np.maximum(np.diff(c), 0)
    l = np.maximum(-np.diff(c), 0)
    ag, al = g[-period:].mean(), l[-period:].mean()
    return 100.0 if al == 0 else 100 - 100 / (1 + ag / al)


d["rsi"] = [calc_rsi(C[i - 14:i + 1]) if i >= 14 else np.nan for i in range(N)]
for h in (20, 60):
    d[f"fwd{h}"] = (d.spy_close.shift(-h) / d.spy_close - 1) * 100
mae = [np.nan] * N
for i in range(N - 20):
    mae[i] = (C[i + 1:i + 21].min() / C[i] - 1) * 100
d["mae20"] = mae

f = pd.read_csv("flow_history.csv", parse_dates=["date"])
for col, nm in (("smh_spy", "smh10"), ("rsp_spy", "rsp10"), ("hyg_ief", "hygief10"),
                ("defensive_cyclical", "defcyc10")):
    f[nm] = (f[col] / f[col].shift(10) - 1) * 100
d = d.merge(f[["date", "smh10", "rsp10", "hygief10", "defcyc10"]], on="date", how="left")


def era(dt):
    return "pre2010" if dt.year < 2010 else ("2010-17" if dt.year < 2018 else "2018+")


d["era"] = d.date.apply(era)

base_leg = (d.composite_score >= 1) & (d.vix > 17)
RAW = {
    "SB": (base_leg & (d.rsi < 50) & (d["skew"] > 138)).values,
    "SBX": (base_leg & (d.rsi < 50)).values,
    "SB_rsi40": (base_leg & (d.rsi < 40) & (d["skew"] > 138)).values,
    "SBX_rsi40": (base_leg & (d.rsi < 40)).values,
}


def episode_info(fire, close, comp):
    """per-day: episode id, first-fire index, #fires in prior 10 days, invalidated flag"""
    n = len(fire)
    ep = np.full(n, -1)
    first = np.full(n, -1)
    prior10 = np.zeros(n, dtype=int)
    inval = np.zeros(n, dtype=bool)
    last, cur, i0, inv_from = None, -1, -1, None
    for i in range(n):
        prior10[i] = int(fire[max(0, i - 10):i].sum())
        # invalidation check for the running episode (before deciding today's fire)
        if i0 >= 0 and inv_from is None and i - i0 <= 20:
            r = (close[i] / close[i0] - 1) * 100
            if r <= -5 or (r <= -3 and comp[i] is not None and not np.isnan(comp[i]) and comp[i] < 1):
                inv_from = i
        if fire[i]:
            if last is None or i - last > 10:
                cur += 1
                i0 = i
                inv_from = None
            last = i
            ep[i] = cur
            first[i] = i0
            inval[i] = inv_from is not None and i >= inv_from
    return ep, first, prior10, inval


def stats(mask, frame=None):
    x = (frame if frame is not None else d)[mask]
    x = x[x.fwd20.notna()]
    if len(x) == 0:
        return OrderedDict(n=0)
    m = x.mae20
    return OrderedDict(
        n=int(len(x)),
        hit20=round(100 * (x.fwd20 > 0).mean(), 1),
        fwd20=round(x.fwd20.mean(), 2),
        med20=round(x.fwd20.median(), 2),
        fwd60=round(x.fwd60.mean(), 2) if x.fwd60.notna().any() else None,
        mae20=round(m.mean(), 2),
        p_mae3=round(100 * (m <= -3).mean(), 1),
        p_mae5=round(100 * (m <= -5).mean(), 1),
        sum20=round(x.fwd20.sum(), 1),
    )


def fmt(tag, s):
    if s.get("n", 0) == 0:
        return f"  {tag:<34} n=  0"
    return (f"  {tag:<34} n={s['n']:4d} hit {s['hit20']:5.1f}% fwd20 {s['fwd20']:+6.2f} (med {s['med20']:+6.2f}) "
            f"fwd60 {s['fwd60'] if s['fwd60'] is None else format(s['fwd60'], '+6.2f')} MAE20 {s['mae20']:+6.2f} "
            f"P(<=-3) {s['p_mae3']:5.1f}% P(<=-5) {s['p_mae5']:5.1f}% sum {s['sum20']:+7.1f}")


ERAS = [("full", None), ("pre2010", "pre2010"), ("2010-17", "2010-17"), ("2018+", "2018+")]

lines = []
P = lambda s="": lines.append(s)

for proxy in ("SB", "SBX"):
    fire = RAW[proxy]
    ep, first, prior10, inval = episode_info(fire, C, d.composite_score.values)
    firstfire = fire & (first == np.arange(N))
    refire = fire & ~firstfire
    below_first = np.array([fire[i] and C[i] < C[first[i]] for i in range(N)])
    hot = prior10 >= 3
    va = fire & hot & below_first & ~firstfire          # (a) suppressed
    vR = fire & ((d.smh10 <= -6) & (d.rsp10 >= 2.5)).values
    vOR = fire & ((d.smh10 <= -6) | (d.defcyc10 >= 3)).values
    vRC = vR & (d.hygief10 <= -1).values
    vC = fire & (d.hygief10 <= -1).values
    vd = fire & inval & below_first                      # (d) suppressed
    r40 = RAW[proxy + "_rsi40"]
    vc = fire & ~r40                                     # (c) suppressed (RSI 40-50)
    has_flow = (d.smh10.notna() & d.rsp10.notna()).values
    has_cred = d.hygief10.notna().values

    sets = OrderedDict([
        ("base (all days)", np.ones(N, dtype=bool)),
        ("proxy fires (current rule)", fire),
        ("  first fires", firstfire),
        ("  re-fires", refire),
        ("(a) kept", fire & ~va),
        ("(a) SUPPRESSED re-fire-below", va),
        ("(b) V_R kept", fire & ~vR),
        ("(b) V_R SUPPRESSED", vR),
        ("(b) V_OR kept", fire & ~vOR),
        ("(b) V_OR SUPPRESSED", vOR),
        ("(b) V_RC kept", fire & ~vRC),
        ("(b) V_RC SUPPRESSED", vRC),
        ("(b) V_C kept", fire & ~vC),
        ("(b) V_C SUPPRESSED", vC),
        ("(c) RSI<40 kept", fire & r40),
        ("(c) SUPPRESSED (RSI 40-50)", vc),
        ("(d) kept", fire & ~vd),
        ("(d) SUPPRESSED invalidated", vd),
        ("(a)+(d) kept", fire & ~va & ~vd),
        ("(a)|(d) SUPPRESSED", va | vd),
    ])
    OUT[proxy] = OrderedDict()
    P(f"===== {proxy} =====  raw fire days {int(fire.sum())}, episodes {int(firstfire.sum())}; "
      f"fires with SMH/RSP data {int((fire & has_flow).sum())}, with HYG/IEF data {int((fire & has_cred).sum())}")
    for en, ev in ERAS:
        emask = np.ones(N, dtype=bool) if ev is None else (d.era == ev).values
        if proxy == "SB" and ev == "pre2010":
            continue
        P(f"--- {proxy} {en}")
        OUT[proxy][en] = OrderedDict()
        for k, m in sets.items():
            s = stats(m & emask)
            OUT[proxy][en][k] = s
            P(fmt(k, s))
    # failure / cost cases for (a) and (d): suppressed episodes, one line per episode
    P(f"--- {proxy} episodes with suppressed days ((a) or (d)); per episode: first-fire date/close, "
      f"#suppressed, avg fwd20 of suppressed, avg MAE20 of suppressed, first-fire fwd20")
    sup = va | vd
    rows = []
    for e in sorted(set(ep[sup])):
        idx = np.where((ep == e) & sup)[0]
        i0 = first[idx[0]]
        x = d.iloc[idx]
        rows.append(dict(ep_first=str(d.date[i0].date()), first_close=round(C[i0], 2), n_sup=len(idx),
                         n_a=int(va[idx].sum()), n_d=int(vd[idx].sum()),
                         sup_fwd20=round(x.fwd20.mean(), 2) if x.fwd20.notna().any() else None,
                         sup_mae20=round(x.mae20.mean(), 2) if x.mae20.notna().any() else None,
                         first_fwd20=round(d.fwd20[i0], 2) if not np.isnan(d.fwd20[i0]) else None))
    for r in rows:
        P(f"  {r['ep_first']} P0={r['first_close']:8.2f} sup={r['n_sup']:2d} (a {r['n_a']:2d}, d {r['n_d']:2d}) "
          f"sup fwd20 {r['sup_fwd20']} sup MAE20 {r['sup_mae20']} | first-fire fwd20 {r['first_fwd20']}")
    OUT[proxy]["suppressed_episodes"] = rows
    P()

# --------------------------------------------------------------- live replay
P("===== LIVE replay: regime_log.csv STRONG_BUY days =====")
g = pd.read_csv("gex_log.csv")
g = g[g.ticker == "SPY"][["date", "spot_price"]].dropna()
g["date"] = pd.to_datetime(g.date)
g = g.groupby("date").spot_price.last().reset_index().sort_values("date").reset_index(drop=True)
rl = pd.read_csv("regime_log.csv", parse_dates=["date"]).groupby("date").last().reset_index()
L = g.merge(rl[["date", "regime_signal", "composite_score", "spy_rsi", "vix", "skew", "gex_b"]], on="date", how="left")
L = L.merge(f[["date", "smh10", "rsp10", "hygief10", "defcyc10"]], on="date", how="left")
LC = L.spot_price.values.astype(float)
LN = len(L)
lf = (L.regime_signal == "STRONG_BUY").values
ep, first, prior10, inval = episode_info(lf, LC, L.composite_score.values)
last_close = LC[-1]
live_rows = []
for i in np.where(lf)[0]:
    i0 = first[i]
    below = LC[i] < LC[i0]
    a = (i != i0) and prior10[i] >= 3 and below
    dd = inval[i] and below
    r = L.iloc[i]
    vR = (r.smh10 <= -6) and (r.rsp10 >= 2.5)
    vOR = (r.smh10 <= -6) or (r.defcyc10 >= 3)
    vRC = vR and (r.hygief10 <= -1)
    vC = r.hygief10 <= -1
    c40 = r.spy_rsi >= 40
    j20 = i + 20
    fwd20 = round((LC[j20] / LC[i] - 1) * 100, 2) if j20 < LN else None
    todate = round((last_close / LC[i] - 1) * 100, 2)
    m20 = round((LC[i + 1:min(j20, LN - 1) + 1].min() / LC[i] - 1) * 100, 2) if i + 1 < LN else None
    live_rows.append(OrderedDict(date=str(r.date.date()), close=LC[i], ep_first=str(L.date[i0].date()),
                                 prior10=int(prior10[i]), comp=r.composite_score, rsi=r.spy_rsi,
                                 smh10=None if pd.isna(r.smh10) else round(r.smh10, 2),
                                 rsp10=None if pd.isna(r.rsp10) else round(r.rsp10, 2),
                                 hygief10=None if pd.isna(r.hygief10) else round(r.hygief10, 2),
                                 defcyc10=None if pd.isna(r.defcyc10) else round(r.defcyc10, 2),
                                 a=bool(a), d=bool(dd), V_R=bool(vR), V_OR=bool(vOR), V_RC=bool(vRC), V_C=bool(vC),
                                 rsi_ge40=bool(c40), fwd20=fwd20, mae20_to_date=m20, to_date=todate))
P(f"  latest SPY close {L.date.iloc[-1].date()} {last_close}")
for r in live_rows:
    flags = ",".join(k for k in ("a", "d", "V_R", "V_OR", "V_RC", "V_C", "rsi_ge40") if r[k]) or "-"
    P(f"  {r['date']} {r['close']:8.2f} ep {r['ep_first']} p10={r['prior10']:2d} comp {r['comp']:+4.1f} rsi {r['rsi']:5.1f} "
      f"smh10 {r['smh10']} rsp10 {r['rsp10']} hy/ief10 {r['hygief10']} defcyc10 {r['defcyc10']} | suppress: {flags:<28} "
      f"fwd20 {r['fwd20']} MAE20 {r['mae20_to_date']} to-date {r['to_date']}")


def live_group(key, neg=False):
    sel = [r for r in live_rows if (not r[key]) if neg] if neg else [r for r in live_rows if r[key]]
    return sel


P("  Live summary (20d resolved where available; to-date otherwise):")
for key in ("a", "d", "V_R", "V_OR", "V_RC", "V_C", "rsi_ge40"):
    sup = [r for r in live_rows if r[key]]
    kept = [r for r in live_rows if not r[key]]
    def s(rs):
        res = [r["fwd20"] for r in rs if r["fwd20"] is not None]
        td = [r["to_date"] for r in rs]
        return (f"n={len(rs):2d} resolved20 {len(res):2d} avg20 {np.mean(res):+.2f}" if res else f"n={len(rs):2d} resolved20  0") + \
            (f" to-date avg {np.mean(td):+.2f}" if td else "")
    P(f"   {key:<9} suppressed: {s(sup)} | kept: {s(kept)}")
OUT["live"] = live_rows

open("research/p8_refire_veto_output.txt", "w").write("\n".join(lines) + "\n")
json.dump(OUT, open("research/p8_refire_veto_results.json", "w"), indent=1, default=lambda o: o.item() if hasattr(o, "item") else str(o))
print("\n".join(lines))
