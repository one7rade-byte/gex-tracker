"""P10: DEFENSIVE/CRISIS vs "first RSI<30 after a shock".

Question (IDEA_BACKLOG P10): live 2026-11-20 regime_signal was DEFENSIVE on the
same close (690.43) where the RSI<30-after-shock ledger entry fired, the best entry
in the Nov-5 event. Should DEFENSIVE suppress "add" language on a post-shock
RSI<30 day?

Definitions (fixed before looking at results):
  shock      SPY close-to-close <= -3.5% (THR, argv[1])
  window     day t is in a shock window if a shock close occurred at s with
             0 <= t - s <= 20 trading days
  set S      window days with RSI14 < 30 (simple-average RSI, as deep_history_backtest.py)
  DEF        regime_signal in {DEFENSIVE, CRISIS} (deep log; gex=None so this is
             composite <= -3 or HYG < 74, CRISIS = HYG < 68)
  first      first S day in each shock window cluster (event level, no overlap)
Outcomes from the close: fwd5/20/60, hit, MAE20/MAE60 (worst close t+1..t+h vs
entry, %), P(MAE20 <= -5), and "lower low" = a close below the entry within 20d.
Prices: deep log pre-1999, flow_history.csv 1999+ (to 2026-12-09) so late-sample
outcomes resolve; regime_signal only exists through 2026-08-21.
Run from the repo root.
"""
import csv, json, sys, statistics as st

THR = float(sys.argv[1]) if len(sys.argv) > 1 else -3.5
WIN = int(sys.argv[2]) if len(sys.argv) > 2 else 20

deep = {r["date"]: r for r in csv.DictReader(open("deep_history_backtest_log.csv"))}
rows = []
for d, r in deep.items():
    if d < "1999-01-01":
        rows.append(dict(date=d, spy=float(r["spy_close"])))
for r in csv.DictReader(open("flow_history.csv")):
    if r["spy"]:
        rows.append(dict(date=r["date"], spy=float(r["spy"])))
rows.sort(key=lambda x: x["date"])
for r in rows:
    dr = deep.get(r["date"])
    r["sig"] = dr["regime_signal"] if dr else None
    r["comp"] = float(dr["composite_score"]) if dr and dr["composite_score"] else None
    r["hyg"] = float(dr["hyg"]) if dr and dr["hyg"] else None
    r["vix"] = float(dr["vix"]) if dr and dr["vix"] else None
P = [r["spy"] for r in rows]
N = len(P)


def rsi(i, n=14):
    if i < n: return None
    g = [max(P[k] - P[k-1], 0) for k in range(i-n+1, i+1)]
    l = [max(P[k-1] - P[k], 0) for k in range(i-n+1, i+1)]
    al = sum(l) / n
    return 100.0 if al == 0 else 100 - 100 / (1 + (sum(g) / n) / al)


R = [rsi(i) for i in range(N)]
shock = [i > 0 and (P[i] / P[i-1] - 1) * 100 <= THR for i in range(N)]
last_shock = [None] * N
ls = None
for i in range(N):
    if shock[i]: ls = i
    last_shock[i] = ls
inwin = [last_shock[i] is not None and i - last_shock[i] <= WIN for i in range(N)]


def out(i):
    o = {}
    for h in (5, 20, 60):
        o[f"f{h}"] = (P[i+h] / P[i] - 1) * 100 if i + h < N else None
    for h in (20, 60):
        o[f"mae{h}"] = (min(P[i+1:i+h+1]) / P[i] - 1) * 100 if i + h < N else None
    return o


def era(d): return "pre-2010" if d < "2010" else ("2010-17" if d < "2018" else "2018+")


def stats(idx):
    os_ = [out(i) for i in idx]
    def m(k):
        v = [o[k] for o in os_ if o[k] is not None]
        return (round(st.mean(v), 2), round(st.median(v), 2), len(v)) if v else (None, None, 0)
    f20 = [o["f20"] for o in os_ if o["f20"] is not None]
    f60 = [o["f60"] for o in os_ if o["f60"] is not None]
    m20 = [o["mae20"] for o in os_ if o["mae20"] is not None]
    return dict(n=len(idx),
                f5=m("f5"), f20=m("f20"), f60=m("f60"),
                hit20=round(100 * sum(x > 0 for x in f20) / len(f20), 1) if f20 else None,
                hit60=round(100 * sum(x > 0 for x in f60) / len(f60), 1) if f60 else None,
                mae20=m("mae20"), mae60=m("mae60"),
                p_mae20_le5=round(100 * sum(x <= -5 for x in m20) / len(m20), 1) if m20 else None)


def fmt(name, s):
    g = lambda t: "  n/a" if t[0] is None else f"{t[0]:+6.2f} ({t[1]:+6.2f})"
    return (f"{name:<38} n={s['n']:>4} | f5 {g(s['f5'])} | f20 {g(s['f20'])} hit {s['hit20']} | "
            f"f60 {g(s['f60'])} hit {s['hit60']} | MAE20 {g(s['mae20'])} P<=-5 {s['p_mae20_le5']} | MAE60 {g(s['mae60'])}")


has_sig = [i for i in range(N) if rows[i]["sig"]]
isdef = lambda i: rows[i]["sig"] in ("DEFENSIVE", "CRISIS")
S = [i for i in has_sig if inwin[i] and R[i] is not None and R[i] < 30]
W = [i for i in has_sig if inwin[i]]

# first S day per shock cluster (a cluster = days sharing the same window chain)
firsts, seen = [], set()
for i in S:
    # cluster key: first shock in a chain where shocks are <= WIN apart
    s = last_shock[i]
    k = s
    while True:
        prev = last_shock[k-1] if k > 0 else None
        if prev is not None and k - prev <= WIN: k = prev
        else: break
    if k not in seen:
        seen.add(k); firsts.append(i)

res = {"thr": THR, "win": WIN, "sets": {}, "by_era": {}, "firsts": []}
L = []
def add(name, idx):
    s = stats(idx); res["sets"][name] = s; L.append(fmt(name, s))

L.append(f"P10 DEFENSIVE vs post-shock RSI<30 | shock <= {THR}% | window {WIN}d | "
         f"regime_signal {rows[has_sig[0]]['date']}..{rows[has_sig[-1]]['date']} | prices to {rows[-1]['date']}")
L.append("mean (median); MAE in % from entry close")
add("ALL days", has_sig)
add("ALL DEF days", [i for i in has_sig if isdef(i)])
add("ALL non-DEF days", [i for i in has_sig if not isdef(i)])
add("ALL RSI<30 days", [i for i in has_sig if R[i] is not None and R[i] < 30])
add("RSI<30 outside shock window", [i for i in has_sig if R[i] is not None and R[i] < 30 and not inwin[i]])
add("shock window days", W)
add("shock window, RSI>=30, DEF", [i for i in W if R[i] is not None and R[i] >= 30 and isdef(i)])
add("shock window, RSI>=30, not DEF", [i for i in W if R[i] is not None and R[i] >= 30 and not isdef(i)])
add("S = window & RSI<30", S)
add("S & DEF", [i for i in S if isdef(i)])
add("S & not DEF", [i for i in S if not isdef(i)])
add("S & DEFENSIVE only", [i for i in S if rows[i]["sig"] == "DEFENSIVE"])
add("S & CRISIS", [i for i in S if rows[i]["sig"] == "CRISIS"])
add("S & DEF via composite<=-3 (HYG>=74/na)", [i for i in S if isdef(i) and (rows[i]["hyg"] is None or rows[i]["hyg"] >= 74)])
add("S & DEF via HYG<74", [i for i in S if isdef(i) and rows[i]["hyg"] is not None and rows[i]["hyg"] < 74])
add("FIRST S day per cluster", firsts)
add("FIRST & DEF", [i for i in firsts if isdef(i)])
add("FIRST & not DEF", [i for i in firsts if not isdef(i)])

L.append("\nBy era")
for e in ("pre-2010", "2010-17", "2018+"):
    for name, idx in (("ALL", has_sig), ("S", S), ("FIRST", firsts)):
        sub = [i for i in idx if era(rows[i]["date"]) == e]
        for lab, ss in (("DEF", [i for i in sub if isdef(i)]), ("notDEF", [i for i in sub if not isdef(i)])):
            s = stats(ss); res["by_era"][f"{e}|{name}|{lab}"] = s
            L.append(fmt(f"{e} {name} {lab}", s))

L.append("\nFirst S day per cluster (date, close, RSI, regime, composite, HYG, VIX, f20, f60, MAE20, MAE60)")
for i in firsts:
    o = out(i); r = rows[i]
    rec = dict(date=r["date"], close=round(P[i], 2), rsi=round(R[i], 1), sig=r["sig"], comp=r["comp"], hyg=r["hyg"],
               vix=r["vix"], days_after_shock=i - last_shock[i], **{k: (round(v, 2) if v is not None else None) for k, v in o.items()})
    res["firsts"].append(rec)
    L.append(f"  {rec['date']} {rec['close']:>8} RSI {rec['rsi']:>4} {rec['sig']:<11} comp {rec['comp']!s:>5} HYG {rec['hyg']!s:>6} "
             f"VIX {rec['vix']!s:>6} d+{rec['days_after_shock']:>2} | f20 {rec['f20']!s:>7} f60 {rec['f60']!s:>7} "
             f"MAE20 {rec['mae20']!s:>7} MAE60 {rec['mae60']!s:>7}")

# episode-level DEF share: how many S days per cluster were DEF
L.append("\nS days by cluster: n S days, n DEF")
cl = {}
for i in S:
    s = last_shock[i]; k = s
    while True:
        prev = last_shock[k-1] if k > 0 else None
        if prev is not None and k - prev <= WIN: k = prev
        else: break
    cl.setdefault(rows[k]["date"], []).append(i)
for k, idx in cl.items():
    nd = sum(isdef(i) for i in idx)
    s = stats(idx)
    L.append(f"  cluster {k}: S={len(idx):>2} DEF={nd:>2} | f20 mean {s['f20'][0]} | MAE20 mean {s['mae20'][0]}")
res["clusters"] = {k: dict(n=len(v), n_def=sum(isdef(i) for i in v)) for k, v in cl.items()}


# Wait analysis on FIRST S days: entry rules to a common endpoint T+60 from the first S day.
#  A  enter at first S close
#  W1 enter at the first later close where regime_signal is not DEF (within 60d; else cash)
#  W2 enter at the first later close with RSI14 >= 40 (within 60d; else cash)
#  W3 enter at the first later close where RSI14 < 30 again after RSI had gone >= 30 (the 'retest'; else cash)
L.append("\nWait rules from the FIRST S day, common endpoint T+60 (cash if never fired). ret / MAE to T+60")
res["wait"] = []
def entry_rules(t):
    out_ = {"A": t}
    w1 = next((i for i in range(t+1, min(N, t+61)) if rows[i]["sig"] and not isdef(i)), None)
    w2 = next((i for i in range(t+1, min(N, t+61)) if R[i] is not None and R[i] >= 40), None)
    w3, up = None, False
    for i in range(t+1, min(N, t+61)):
        if R[i] is not None and R[i] >= 30: up = True
        elif up and R[i] is not None and R[i] < 30: w3 = i; break
    out_.update(W1=w1, W2=w2, W3=w3)
    return out_
agg = {}
for t in firsts:
    if t + 60 >= N: continue
    e = t + 60
    rec = {"date": rows[t]["date"], "def": isdef(t)}
    for k, i in entry_rules(t).items():
        if i is None:
            rec[k] = (0.0, 0.0, None)
        else:
            rec[k] = (round((P[e]/P[i]-1)*100, 2), round(min(0.0, (min(P[i+1:e+1])/P[i]-1)*100) if i < e else 0.0, 2), i - t)
        agg.setdefault((isdef(t), k), []).append(rec[k])
    res["wait"].append(rec)
    L.append(f"  {rec['date']} {'DEF ' if rec['def'] else 'nDEF'} " + " | ".join(
        f"{k} {rec[k][0]:+6.2f}/{rec[k][1]:+6.2f} lag {rec[k][2]}" for k in ("A", "W1", "W2", "W3")))
for d in (True, False):
    for k in ("A", "W1", "W2", "W3"):
        v = agg.get((d, k), [])
        if not v: continue
        a = [x for x in agg[(d, "A")]]
        dret = [x[0]-y[0] for x, y in zip(v, a)]; dmae = [x[1]-y[1] for x, y in zip(v, a)]
        L.append(f"  {'DEF ' if d else 'nDEF'} {k}: n={len(v)} fired {sum(x[2] is not None for x in v)} | ret mean {st.mean(x[0] for x in v):+.2f} "
                 f"med {st.median(x[0] for x in v):+.2f} | MAE mean {st.mean(x[1] for x in v):+.2f} | vs A dret {st.mean(dret):+.2f} (med {st.median(dret):+.2f}) "
                 f"dMAE {st.mean(dmae):+.2f} (med {st.median(dmae):+.2f})")

tag = "" if (THR, WIN) == (-3.5, 20) else f"_{abs(THR)}_{WIN}"
open(f"research/p10_defensive_rsi30_output{tag}.txt", "w").write("\n".join(L) + "\n")
json.dump(res, open(f"research/p10_defensive_rsi30_results{tag}.json", "w"), indent=1)
print("\n".join(L))
