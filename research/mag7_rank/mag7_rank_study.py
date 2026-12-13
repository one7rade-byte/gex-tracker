"""Mag 7 ranking study: on a buy day, does picking a Mag 7 name by a simple
ranking beat just buying QQQ?

Adapted from the PULL -> RANK -> SWAP idea (deHaan, Lee, Liu & Noh 2025,
"The Shadow Price of 'Public' Information"): rank a group of similar assets
on public data and tilt toward the top. Here the group is the Mag 7 and the
question is narrow: on the days our ladder says "buy", which name to buy.

Samples
  buy_days : first SPY close <= -8% from its all-time closing high in each
             drawdown episode since 2010 (the ladder's Buy 1). An episode
             ends when SPY closes at a new high.
  deep_days: first close <= -15% in an episode (deep-drop leg).
  in_dd    : every 5th trading day while SPY is <= -8% from its high
             (overlapping, more observations, not independent).
  monthly  : every month-end since 2010 (baseline: does the ranking work
             in general, not just in drops?)

Rankings (computed only from data up to that close)
  deepest_dd   : furthest below its own 252-day high
  lowest_rsi   : lowest 14-day RSI
  mom_12_1     : best 12-month return skipping the last month
  strongest    : closest to its own 252-day high (relative strength)
  dd_no_shock  : deepest_dd, but names with a news-shock drop in the prior
                 20 trading days (research/news_shock/shock_events.csv)
                 are ranked last

Outcomes: total return (adjusted close) 126 and 252 trading days later.
Survivorship bias: these seven names are the biggest winners of the period
by construction, so ANY Mag 7 pick beats QQQ in hindsight. The fair test is
within the group: does the top-ranked name beat the bottom-ranked name and
the equal-weight basket of all seven?
"""
import csv, json, math, os, statistics as st, time
from datetime import datetime, timezone
import requests

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
NAMES = ["AAPL", "MSFT", "GOOGL", "AMZN", "NVDA", "META", "TSLA"]
TICKERS = NAMES + ["QQQ", "SPY"]
START = datetime(2008, 6, 1, tzinfo=timezone.utc)
STUDY_FROM = "2010-01-01"
H = (126, 252)
YH = {"User-Agent": "Mozilla/5.0"}


def yahoo_adj(tk):
    out = {}
    p1, now = int(START.timestamp()), int(time.time())
    step = 3 * 365 * 86400
    while p1 < now:
        p2 = min(p1 + step, now)
        for base in ("query1", "query2"):
            try:
                r = requests.get(f"https://{base}.finance.yahoo.com/v8/finance/chart/{tk}"
                                 f"?interval=1d&period1={p1}&period2={p2}&events=div,split",
                                 headers=YH, timeout=20)
                res = (r.json().get("chart") or {}).get("result")
                if not res:
                    continue
                ind = res[0]["indicators"]
                adj = (ind.get("adjclose") or [{}])[0].get("adjclose") or ind["quote"][0]["close"]
                for i, t in enumerate(res[0].get("timestamp") or []):
                    if i < len(adj) and adj[i] is not None:
                        out[datetime.fromtimestamp(t, tz=timezone.utc).date().isoformat()] = adj[i]
                break
            except Exception:
                continue
        p1 = p2
        time.sleep(0.2)
    return out


def rsi14(closes):
    if len(closes) < 30:
        return None
    g = l = 0.0
    for i in range(1, 15):
        d = closes[i] - closes[i - 1]
        g += max(d, 0); l += max(-d, 0)
    g /= 14; l /= 14
    for i in range(15, len(closes)):
        d = closes[i] - closes[i - 1]
        g = (g * 13 + max(d, 0)) / 14
        l = (l * 13 + max(-d, 0)) / 14
    return 100.0 if l == 0 else 100 - 100 / (1 + g / l)


def spearman(a, b):
    n = len(a)
    if n < 3:
        return None
    def rk(x):
        o = sorted(range(n), key=lambda i: x[i]); r = [0] * n
        for k, i in enumerate(o): r[i] = k
        return r
    ra, rb = rk(a), rk(b)
    ma, mb = st.mean(ra), st.mean(rb)
    num = sum((x - ma) * (y - mb) for x, y in zip(ra, rb))
    den = math.sqrt(sum((x - ma) ** 2 for x in ra) * sum((y - mb) ** 2 for y in rb))
    return num / den if den else None


def main():
    px = {tk: yahoo_adj(tk) for tk in TICKERS}
    counts = {tk: len(v) for tk, v in px.items()}
    print("rows", counts)
    dates = sorted(px["SPY"])
    idx = {d: i for i, d in enumerate(dates)}
    series = {tk: [px[tk].get(d) for d in dates] for tk in TICKERS}

    shocks = {}
    with open(os.path.join(ROOT, "research", "news_shock", "shock_events.csv"), newline="") as fh:
        for r in csv.DictReader(fh):
            if r["ticker"] in NAMES and r["date"] in idx:
                shocks.setdefault(r["ticker"], []).append(idx[r["date"]])

    # SPY drawdown episodes
    spy = series["SPY"]
    ath, dd = 0, []
    for c in spy:
        ath = max(ath, c); dd.append(c / ath - 1)
    samples = {"buy_days": [], "deep_days": [], "in_dd": [], "monthly": []}
    hit8 = hit15 = False
    k = 0
    for i, d in enumerate(dates):
        if dd[i] >= 0:
            hit8 = hit15 = False
        if d < STUDY_FROM:
            continue
        if dd[i] <= -0.08 and not hit8:
            hit8 = True; samples["buy_days"].append(i)
        if dd[i] <= -0.15 and not hit15:
            hit15 = True; samples["deep_days"].append(i)
        if dd[i] <= -0.08:
            if k % 5 == 0: samples["in_dd"].append(i)
            k += 1
        if i + 1 < len(dates) and dates[i + 1][:7] != d[:7]:
            samples["monthly"].append(i)

    def feats(tk, i):
        s = series[tk]
        if i < 260 or s[i] is None or s[i - 252] is None or any(x is None for x in s[i - 252:i + 1]):
            return None
        win = s[i - 252:i + 1]
        f = {"dd": s[i] / max(win) - 1,
             "rsi": rsi14(s[i - 60:i + 1]),
             "mom": s[i - 21] / s[i - 252] - 1,
             "shock": any(i - 20 <= j <= i for j in shocks.get(tk, []))}
        return f

    def fwd(tk, i, h):
        s = series[tk]
        if i + h >= len(s) or s[i] is None or s[i + h] is None:
            return None
        return s[i + h] / s[i] - 1

    RANKERS = {  # higher score = ranked first
        "deepest_dd": lambda f: -f["dd"],
        "lowest_rsi": lambda f: -f["rsi"],
        "mom_12_1": lambda f: f["mom"],
        "strongest": lambda f: f["dd"],
        "dd_no_shock": lambda f: -f["dd"] - (10 if f["shock"] else 0),
    }

    rows, summary = [], {"built": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                         "rows_per_ticker": counts, "samples": {}}
    for sname, ids in samples.items():
        out = {"n_dates": len(ids), "dates": [dates[i] for i in ids] if sname in ("buy_days", "deep_days") else None}
        for h in H:
            per = {"top1": {}, "top2": {}, "bottom1": {}, "ic": {}}
            base = {"qqq": [], "spy": [], "ew7": []}
            for i in ids:
                fs = {tk: feats(tk, i) for tk in NAMES}
                fs = {tk: f for tk, f in fs.items() if f and f["rsi"] is not None}
                fr = {tk: fwd(tk, i, h) for tk in fs}
                fr = {tk: r for tk, r in fr.items() if r is not None}
                q = fwd("QQQ", i, h)
                if len(fr) < 4 or q is None:
                    continue
                ew = st.mean(fr.values())
                base["qqq"].append(q); base["spy"].append(fwd("SPY", i, h)); base["ew7"].append(ew)
                for rn, fn in RANKERS.items():
                    order = sorted(fr, key=lambda tk: fn(fs[tk]), reverse=True)
                    t1, t2, b1 = fr[order[0]], st.mean(fr[t] for t in order[:2]), fr[order[-1]]
                    for key, v in (("top1", t1), ("top2", t2), ("bottom1", b1)):
                        per[key].setdefault(rn, []).append((v, q, ew))
                    ic = spearman([fn(fs[t]) for t in fr], [fr[t] for t in fr])
                    if ic is not None:
                        per["ic"].setdefault(rn, []).append(ic)
                    if sname in ("buy_days", "deep_days"):
                        rows.append({"sample": sname, "date": dates[i], "h": h, "ranker": rn,
                                     "top1": order[0], "top2": order[1], "bottom1": order[-1],
                                     "top1_ret": round(t1 * 100, 1), "top2_ret": round(t2 * 100, 1),
                                     "bottom1_ret": round(b1 * 100, 1), "ew7_ret": round(ew * 100, 1),
                                     "qqq_ret": round(q * 100, 1)})

            def stats(v):
                return {"mean": round(st.mean(v) * 100, 1), "median": round(st.median(v) * 100, 1)} if v else None

            hs = {"n": len(base["qqq"]), "qqq": stats(base["qqq"]), "spy": stats([x for x in base["spy"] if x is not None]),
                  "ew7": stats(base["ew7"]), "rankers": {}}
            for rn in RANKERS:
                t1 = per["top1"].get(rn, []); t2 = per["top2"].get(rn, []); b1 = per["bottom1"].get(rn, [])
                if not t1:
                    continue
                hs["rankers"][rn] = {
                    "top1": stats([a for a, _, _ in t1]),
                    "top2": stats([a for a, _, _ in t2]),
                    "bottom1": stats([a for a, _, _ in b1]),
                    "top1_beats_qqq_pct": round(100 * sum(a > q for a, q, _ in t1) / len(t1)),
                    "top2_beats_ew7_pct": round(100 * sum(a > e for a, _, e in t2) / len(t2)),
                    "top2_minus_ew7_median": round(st.median([a - e for a, _, e in t2]) * 100, 1),
                    "top1_beats_bottom1_pct": round(100 * sum(a > b for (a, _, _), (b, _, _) in zip(t1, b1)) / len(t1)),
                    "top1_worst_vs_qqq": round(min(a - q for a, q, _ in t1) * 100, 1),
                    "mean_ic": round(st.mean(per["ic"][rn]), 3) if per["ic"].get(rn) else None,
                    "ic_positive_pct": round(100 * sum(x > 0 for x in per["ic"][rn]) / len(per["ic"][rn])) if per["ic"].get(rn) else None,
                }
            out[f"h{h}"] = hs
        summary["samples"][sname] = out

    with open(os.path.join(HERE, "mag7_rank_study.json"), "w") as fh:
        json.dump(summary, fh, indent=1)
    with open(os.path.join(HERE, "buy_day_picks.csv"), "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0].keys()) if rows else ["sample"])
        w.writeheader(); w.writerows(rows)
    print(json.dumps(summary["samples"]["buy_days"], indent=1)[:3000])


if __name__ == "__main__":
    main()
