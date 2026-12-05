"""P7: 2-day GEX confirmation before GREEN (live-only, gex_log.csv starts 2026-03-30).

Question: after >= K consecutive negative-GEX days, the first positive-GEX day ("flip") turns the gex
signal GREEN (if VIX < 19). Does requiring a 2nd consecutive positive day reduce false all-clears,
and what does waiting one more day cost?

Data: gex_log.csv (net_gex_b, vix, signal per date, SPY only) + flow_history.csv SPY closes for outcomes.
Outcomes from a close: fwd5/10/20 (%), dip3_10 = min close t+1..t+10 <= -3%, MAE10/MAE20 (worst close
t+1..t+N, %), regneg5 = GEX negative again within the next 5 logged days.
Run: python3 research/p7_gex_flip_confirm.py > research/p7_gex_flip_confirm_output.txt
"""
import json
import numpy as np
import pandas as pd

g = pd.read_csv("gex_log.csv")[["date", "net_gex_b", "vix", "signal", "regime_signal", "spy_rsi_14"]]
f = pd.read_csv("flow_history.csv")[["date", "spy"]]
f = f[f.date >= "2026-01-01"].reset_index(drop=True)
px = f.set_index("date")["spy"]
dates = list(f.date)
pos = {d: i for i, d in enumerate(dates)}
g = g[g.date.isin(pos)].reset_index(drop=True)
g["gpos"] = g.net_gex_b > 0
# GREEN as compute_signal defines it (GEX > 0 and VIX < 19). The logged `signal` text is NOT used: until 2026-11-19
# regime_analyzer mapped regime HOLD to the label "GREEN Hold - pos GEX, vol controlled" regardless of GEX.
g["green"] = (g.net_gex_b > 0) & (g.vix < 19)

def outcome(d):
    i = pos[d]
    c = px.iloc[i]
    out = {}
    for n in (5, 10, 20):
        out[f"fwd{n}"] = (px.iloc[i + n] / c - 1) * 100 if i + n < len(px) else np.nan
    for n in (10, 20):
        if i + n < len(px):
            out[f"mae{n}"] = (px.iloc[i + 1:i + n + 1].min() / c - 1) * 100
        else:
            out[f"mae{n}"] = np.nan
    out["dip3_10"] = (out["mae10"] <= -3) if not np.isnan(out["mae10"]) else np.nan
    return out

rows = []
for j in range(len(g)):
    r = g.iloc[j]
    o = outcome(r.date)
    # consecutive negative streak before j
    k = 0
    while j - 1 - k >= 0 and not g.gpos.iloc[j - 1 - k]:
        k += 1
    nxt = g.gpos.iloc[j + 1] if j + 1 < len(g) else np.nan
    nxt2 = g.gpos.iloc[j + 2] if j + 2 < len(g) else np.nan
    later = g.gpos.iloc[j + 1:j + 6]
    o.update(date=r.date, gex=r.net_gex_b, vix=r.vix, rsi=r.spy_rsi_14, gpos=r.gpos, green=r.green,
             signal=r.signal, regime=r.regime_signal, negstreak=k, next_pos=nxt, next2_pos=nxt2,
             regneg5=(~later).any() if len(later) == 5 else np.nan)
    rows.append(o)
D = pd.DataFrame(rows)

def summ(df, label):
    n = len(df)
    r = df.dropna(subset=["mae10"])
    r20 = df.dropna(subset=["fwd20"])
    s = dict(label=label, n=n, n10=len(r),
             dip3_10=round(r.dip3_10.astype(float).mean() * 100, 1) if len(r) else None,
             fwd5=round(df.fwd5.mean(), 2), fwd10=round(df.fwd10.mean(), 2),
             fwd20=round(r20.fwd20.mean(), 2) if len(r20) else None,
             hit20=round((r20.fwd20 > 0).mean() * 100, 1) if len(r20) else None,
             mae10=round(r.mae10.mean(), 2) if len(r) else None,
             mae20=round(df.mae20.mean(), 2), n20=len(r20))
    print(f"{label:58s} n={n:3d} n10={s['n10']:3d} dip3/10d={s['dip3_10']}% fwd5={s['fwd5']} "
          f"fwd10={s['fwd10']} fwd20={s['fwd20']} (n20={s['n20']}, hit {s['hit20']}%) MAE10={s['mae10']} MAE20={s['mae20']}")
    return s

R = {}
print("Window:", D.date.iloc[0], "->", D.date.iloc[-1], "| outcome closes through", dates[-1])
print("\n== Base rates ==")
R["base_all"] = summ(D, "all logged days")
R["base_gpos"] = summ(D[D.gpos], "GEX > 0 days")
R["base_green"] = summ(D[D.green], "GREEN rule days (GEX>0 & VIX<19)")
R["base_gneg"] = summ(D[~D.gpos], "GEX <= 0 days")

print("\n== Flip days (GEX > 0 after >= K negative days): 1-day flip, by next-day status ==")
for K in (1, 2, 3, 5):
    fl = D[D.gpos & (D.negstreak >= K)]
    R[f"flip_K{K}"] = summ(fl, f"K>={K}: all flips")
    R[f"flip_K{K}_conf"] = summ(fl[fl.next_pos == True], f"K>={K}: flips that held day 2 (from flip close)")
    R[f"flip_K{K}_fail"] = summ(fl[fl.next_pos == False], f"K>={K}: flips that failed day 2 (from flip close)")
    print(f"   K>={K}: GEX negative again within 5 days after flip: "
          f"{fl.regneg5.dropna().astype(float).mean()*100:.1f}% (n={fl.regneg5.notna().sum()})")

print("\n== Waiting for day-2 confirmation: entry at confirm close vs flip close (K>=3) ==")
fl = D[D.gpos & (D.negstreak >= 3)].copy()
conf_rows = []
for _, r in fl.iterrows():
    j = D.index[D.date == r.date][0]
    if j + 1 >= len(D):
        continue
    d2 = D.iloc[j + 1]
    i1, i2 = pos[r.date], pos[d2.date]
    wait_cost = (px.iloc[i2] / px.iloc[i1] - 1) * 100
    end = i1 + 20
    rec = dict(flip=r.date, gex=r.gex, vix=round(r.vix, 2), flip_close=px.iloc[i1], green=r.green, regime=r.regime,
               held=bool(d2.gpos), day2=d2.date, day2_gex=d2.gex, wait_cost=round(wait_cost, 2),
               fwd10_flip=round(r.fwd10, 2) if not np.isnan(r.fwd10) else None,
               fwd20_flip=round(r.fwd20, 2) if not np.isnan(r.fwd20) else None,
               mae10_flip=round(r.mae10, 2) if not np.isnan(r.mae10) else None,
               dip3_10=r.dip3_10,
               regneg5=r.regneg5)
    if d2.gpos:
        rec["fwd10_conf"] = round(d2.fwd10, 2) if not np.isnan(d2.fwd10) else None
        rec["mae10_conf"] = round(d2.mae10, 2) if not np.isnan(d2.mae10) else None
        # same endpoint as flip (t+20 from flip)
        rec["to_flip_t20_conf"] = round((px.iloc[end] / px.iloc[i2] - 1) * 100, 2) if end < len(px) else None
        rec["mae_to_flip_t20_conf"] = round((px.iloc[i2 + 1:end + 1].min() / px.iloc[i2] - 1) * 100, 2) if end < len(px) else None
    rec["mae_to_flip_t20_flip"] = round((px.iloc[i1 + 1:end + 1].min() / px.iloc[i1] - 1) * 100, 2) if end < len(px) else None
    conf_rows.append(rec)
C = pd.DataFrame(conf_rows)
pd.set_option("display.width", 250)
pd.set_option("display.max_columns", 30)
print(C.to_string(index=False))
held = C[C.held]
print(f"\nflips K>=3: {len(C)}; held day 2: {len(held)}; failed day 2: {len(C)-len(held)}")
print(f"avg wait cost (day2 close vs flip close) when held: {held.wait_cost.mean():.2f} (median {held.wait_cost.median():.2f})")
h20 = held.dropna(subset=["to_flip_t20_conf"])
print(f"held, common endpoint flip t+20 (n={len(h20)}): flip-entry ret {h20.fwd20_flip.mean():.2f} vs conf-entry ret "
      f"{h20.to_flip_t20_conf.mean():.2f}; MAE flip {h20.mae_to_flip_t20_flip.mean():.2f} vs conf {h20.mae_to_flip_t20_conf.mean():.2f}")
fail = C[~C.held]
print(f"failed day 2 (would be filtered): n={len(fail)} fwd10 {fail.fwd10_flip.mean():.2f} fwd20 {fail.fwd20_flip.dropna().mean():.2f} "
      f"dip3/10d {fail.dip3_10.dropna().astype(float).mean()*100:.1f}%")
print(f"held day 2 (would pass):     n={len(held)} fwd10 {held.fwd10_flip.mean():.2f} fwd20 {held.fwd20_flip.dropna().mean():.2f} "
      f"dip3/10d {held.dip3_10.dropna().astype(float).mean()*100:.1f}%")
R["flip_table"] = C.to_dict(orient="records")

print("\n== GREEN signal days split by how many consecutive GEX>0 days precede them ==")
D["posstreak"] = 0
ps = 0
for j in range(len(D)):
    ps = ps + 1 if D.gpos.iloc[j] else 0
    D.loc[j, "posstreak"] = ps
gr = D[D.green]
R["green_day1"] = summ(gr[gr.posstreak == 1], "GREEN on 1st positive day")
R["green_day2p"] = summ(gr[gr.posstreak >= 2], "GREEN on 2nd+ positive day")
R["green_day3p"] = summ(gr[gr.posstreak >= 3], "GREEN on 3rd+ positive day")

print("\n== By month (all GEX>0 days after K>=3 flip: dip3/10d) ==")
fl3 = D[D.gpos & (D.negstreak >= 3)].copy()
fl3["m"] = fl3.date.str[:7]
print(fl3.groupby("m").agg(n=("date", "size"), dip=("dip3_10", lambda s: s.dropna().astype(float).mean()),
                            fwd10=("fwd10", "mean")).round(2).to_string())

json.dump(R, open("research/p7_gex_flip_confirm_results.json", "w"), indent=1, default=str)

print("\n== Fair (no look-ahead) comparison: outcomes measured from the DAY-2 close, i.e. when the 2-day rule decides ==")
print("   held = GREEN confirmed on day 2; failed = day 2 back to GEX<=0 (2-day rule never showed GREEN)")
fair = []
for K in (1, 3):
    flk = D[D.gpos & (D.negstreak >= K)]
    for _, r in flk.iterrows():
        j = D.index[D.date == r.date][0]
        if j + 1 >= len(D):
            continue
        d2 = D.iloc[j + 1]
        fair.append(dict(K=K, flip=r.date, held=bool(d2.gpos), fwd5=d2.fwd5, fwd10=d2.fwd10, fwd20=d2.fwd20,
                         mae10=d2.mae10, mae20=d2.mae20, dip3_10=d2.dip3_10))
F = pd.DataFrame(fair)
for K in (1, 3):
    for h in (True, False):
        s = F[(F.K == K) & (F.held == h)]
        r10 = s.dropna(subset=["mae10"])
        print(f"K>={K} {'held  ' if h else 'failed'} n={len(s):2d} (n10={len(r10)}) dip3/10d={r10.dip3_10.astype(float).mean()*100:.1f}% "
              f"fwd5={s.fwd5.mean():.2f} fwd10={s.fwd10.mean():.2f} fwd20={s.fwd20.mean():.2f} "
              f"(n20={s.fwd20.notna().sum()}) MAE10={r10.mae10.mean():.2f} MAE20={s.mae20.mean():.2f}")
        R[f"fair_K{K}_{'held' if h else 'failed'}"] = dict(n=len(s), n10=len(r10), dip3_10=r10.dip3_10.astype(float).mean()*100,
            fwd10=s.fwd10.mean(), fwd20=s.fwd20.mean(), mae10=r10.mae10.mean(), mae20=s.mae20.mean())
print("\nK>=3 failed flips, from day-2 close:")
print(F[(F.K == 3) & (~F.held)].round(2).to_string(index=False))
json.dump(R, open("research/p7_gex_flip_confirm_results.json", "w"), indent=1, default=str)
