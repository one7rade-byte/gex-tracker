"""
macro_chain_backtest.py -- does the oil -> rates -> de-risk chain earn its place?

Replays the frozen RULES in macro_chain.py day by day (no look-ahead: every
percentile uses only past data) from 2008 to today, then asks:

  Tier 1  Did oil ALERT fire before real oil spikes (crude +20%/+25% in 20 days
          to a 60-day high, above its 200-day average)? Lead time? How often
          did ALERT fire with no spike after it (false alarms)?
  Tier 2  After RATE SHOCK / RATE WATCH, did the 2Y yield keep rising, and
          did QQQ underperform SPY (the "long-duration tech gets hit" thesis)?
  Tier 3  Did names on the plateau list lag SPY over the next 60 days, and
          was that worse while tier 2 was active (DE-RISK) than without it?

Pass bar (same standard as research/derisk/): a tier goes from INFORMATION ONLY
to a Quick Action rule only if it beats the base rate by 1.5x in BOTH eras
(2008-2016 and 2017-present). Otherwise it stays information only.

Writes macro_chain_backtest_summary.json and macro_chain_backtest_daily.csv
(the daily tier history lag_study.py uses for alert lead times).
Run from GitHub Actions: .github/workflows/macro_chain_backtest.yml
Not financial advice.
"""
from __future__ import annotations

import csv
import datetime as dt
import json
import os
import statistics as st
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import macro_chain as mc  # noqa: E402

OUT = os.path.join(HERE, "macro_chain_backtest_summary.json")
DAILY = os.path.join(HERE, "macro_chain_backtest_daily.csv")
ERAS = [("2008_2016", dt.date(2008, 1, 1), dt.date(2016, 12, 31)),
        ("2017_present", dt.date(2017, 1, 1), dt.date(2100, 1, 1))]


def spike_events(cal, cl, move, span=20, cooldown=60):
    ev, last = [], None
    for i in range(200, len(cal)):
        c = cl[i]
        w = [x for x in cl[i - span:i] if x is not None]
        if c is None or not w or min(w) <= 5:
            continue
        hi60 = max(x for x in cl[i - 60:i] if x is not None)
        ma200 = mc.sma(cl, i, 200)
        if c / min(w) - 1 >= move and c >= hi60 and ma200 and c >= ma200:
            if last is None or i - last >= cooldown:
                ev.append(i)
                last = i
    return ev


def clusters(days, gap=20):
    starts, prev = [], None
    for i in days:
        if prev is None or i - prev > gap:
            starts.append(i)
        prev = i
    return starts


def fwd(xs, i, n):
    if i + n >= len(xs) or xs[i] is None or xs[i + n] is None:
        return None
    return xs[i + n] / xs[i] - 1


def mean(v):
    v = [x for x in v if x is not None]
    return round(st.mean(v), 4) if v else None


def era_of(d):
    for name, a, b in ERAS:
        if a <= d <= b:
            return name
    return None


def run(S, names=mc.TRACKED, start_idx=None):
    cal, m, A = mc.oil_metrics(S)
    rm = mc.rate_metrics(S, cal)
    cl = mc.align(S["cl"], cal)
    qqq, spy = mc.align(S["qqq"], cal), mc.align(S["spy"], cal)
    y2 = rm["y2"]
    closes = {t: mc.align(S[t.lower()], cal) for t in names if S.get(t.lower())}
    first = start_idx if start_idx is not None else next(
        (i for i, d in enumerate(cal) if d >= dt.date(2008, 1, 1)), 0)

    rows, oil_days, rate_days, plateau = [], [], [], []
    for i in range(first, len(cal)):
        o = mc.oil_tier(cal, m, i)
        r = mc.rate_tier(rm, i, o["level"])
        if o["level"] == "ALERT":
            oil_days.append(i)
        if r["level"] in ("RATE SHOCK", "RATE WATCH"):
            rate_days.append(i)
        active = r["level"] in mc.RATE_ACTIVE
        if i % 5 == 0:  # weekly sampling keeps tier 3 fast and less overlapping
            for t, xs in closes.items():
                sg = mc.plateau_signs(xs, i)
                n = sum(1 for v in sg.values() if v)
                rel = None
                a, b = fwd(xs, i, 60), fwd(spy, i, 60)
                if a is not None and b is not None:
                    rel = a - b
                plateau.append((i, t, n >= mc.RULES["plateau_trigger"], active, rel))
        rows.append({"date": cal[i].isoformat(), "oil_level": o["level"], "oil_count": o["count"],
                     "rate_level": r["level"], "rate_confirmations": r["confirmations"]})

    with open(DAILY, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]) if rows else ["date"])
        w.writeheader()
        w.writerows(rows)

    # ---- tier 1
    tier1 = {}
    starts = clusters(oil_days)
    for move in (0.20, 0.25):
        ev = [e for e in spike_events(cal, cl, move) if e >= first]
        caught, leads, eps = 0, [], []
        for e in ev:
            # caught = an ALERT in the 20 days before the spike day, or within
            # 5 days after it (still early enough to act on the rate tier)
            prior = [s for s in oil_days if e - 20 <= s <= e + 5]
            if prior:
                caught += 1
                leads.append(e - prior[0])
            eps.append({"spike_day": cal[e].isoformat(), "alert_near": bool(prior),
                        "lead_trading_days": (e - prior[0]) if prior else None,
                        "note": "negative lead = alert came after the spike day"})
        hits = sum(1 for s in starts if any(s <= e <= s + 40 for e in ev))
        days = len(cal) - first
        base = sum(1 for i in range(first, len(cal)) if any(i <= e <= i + 40 for e in ev)) / max(days, 1)
        tier1[f"spike_{int(move*100)}pct"] = {
            "spikes": len(ev), "caught_by_alert": caught,
            "median_lead_trading_days": st.median(leads) if leads else None,
            "alert_clusters": len(starts),
            "alerts_followed_by_spike_within_40d": hits,
            "hit_rate": round(hits / len(starts), 3) if starts else None,
            "base_rate_any_day": round(base, 3), "episodes": eps}

    # ---- tier 2
    def after(days_idx, n):
        st_ = clusters(days_idx)
        dy = [None if s + n >= len(y2) or y2[s] is None or y2[s + n] is None
              else (y2[s + n] - y2[s]) * 100 for s in st_]
        rel = [None if fwd(qqq, s, n) is None or fwd(spy, s, n) is None
               else fwd(qqq, s, n) - fwd(spy, s, n) for s in st_]
        return {"episodes": len(st_), "avg_2y_change_bp": mean(dy),
                "avg_qqq_minus_spy": mean(rel),
                "qqq_lagged_share": round(sum(1 for x in rel if x is not None and x < 0)
                                          / max(1, sum(1 for x in rel if x is not None)), 3)}
    alld = list(range(first, len(cal), 20))
    base2 = {"avg_2y_change_bp": mean([None if i + 60 >= len(y2) or y2[i] is None or y2[i + 60] is None
                                       else (y2[i + 60] - y2[i]) * 100 for i in alld]),
             "avg_qqq_minus_spy": mean([None if fwd(qqq, i, 60) is None or fwd(spy, i, 60) is None
                                        else fwd(qqq, i, 60) - fwd(spy, i, 60) for i in alld])}
    tier2 = {"after_rate_signal_60d": after(rate_days, 60), "after_rate_signal_20d": after(rate_days, 20),
             "after_oil_alert_60d": after(oil_days, 60), "all_days_60d": base2}

    # ---- tier 3
    def grp(f):
        v = [p[4] for p in plateau if f(p) and p[4] is not None]
        return {"n": len(v), "avg_60d_vs_spy": mean(v),
                "lagged_spy_share": round(sum(1 for x in v if x < 0) / len(v), 3) if v else None}
    tier3 = {"plateau_with_rate_signal (DE-RISK)": grp(lambda p: p[2] and p[3]),
             "plateau_without_rate_signal": grp(lambda p: p[2] and not p[3]),
             "no_plateau": grp(lambda p: not p[2])}
    tier3["by_era"] = {}
    for name, a, b in ERAS:
        tier3["by_era"][name] = {
            "DE-RISK": grp(lambda p, a=a, b=b: p[2] and p[3] and a <= cal[p[0]] <= b),
            "no_plateau": grp(lambda p, a=a, b=b: not p[2] and a <= cal[p[0]] <= b)}

    res = {"generated_at": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
           "rules": mc.RULES, "date_range": [cal[first].isoformat(), cal[-1].isoformat()],
           "tier1_oil": tier1, "tier2_rates": tier2, "tier3_plateau": tier3,
           "note": ("Small sample: only a handful of real oil spikes since 2008. "
                    "Treat every number as a hypothesis; rules were frozen before this ran.")}
    with open(OUT, "w") as f:
        json.dump(res, f, indent=2, default=str)
    return res


if __name__ == "__main__":
    S = mc.fetch_all(dt.date(2004, 1, 1), backfill=True)  # OVX starts 2007, USL 2007-12
    r = run(S)
    print(json.dumps({k: r[k] for k in ("date_range", "tier2_rates", "tier3_plateau")}, indent=1, default=str)[:3000])
    for k, v in r["tier1_oil"].items():
        print(k, {x: v[x] for x in v if x != "episodes"})
