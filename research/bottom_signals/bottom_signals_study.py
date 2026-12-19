"""Bottom-signal study (2026-12-18).

Question 1 (Ackman fingerprint): on the dates Bill Ackman publicly called
stocks cheap, what did PUBLIC data show, and where did each reading rank
among all 8%+ drawdown days? If his dates stand out on something, that is
a candidate for "what he sees".

Question 2 (signals): since 2011, on every SPY drawdown of 8%+ from its
trailing 252-day high, does any of these mark lows better than buying on
any drawdown day?
  cap        capitulation day: volume >= 2x its 20-day average, down >= 2%
  vix_flip   VIX/VIX3M above 1.05 in the prior 5 days, below 1.0 today
  credit     SPY at a new 20-day closing low, HYG/IEF not at its 20-day low
  dix45      SqueezeMetrics DIX (dark-pool buying) >= 45%
  gex_div    SPY within 2% of its 20-day low, SqueezeMetrics GEX at least
             0.5 sd (60-day) above its 10-day low
  panic_rev  intraday low <= -2% vs prior close, close in top 30% of the
             day's range, volume >= 1.5x
  any2       two or more of the above in a 3-session window

Preregistered pass bar, versus the baseline of buying on any drawdown day
(set before the run, not changed after):
  - 60-day median return at least +2.0 points above the baseline
  - near-low rate >= 40% (episode low within 15 sessions of the signal and
    the signal close within 3% of that low)
  - fired in at least 6 distinct drawdown episodes
  - median further drop over the next 60 sessions no worse than baseline

Fires are de-duplicated: after a fire, the same signal is ignored for
10 sessions. The current episode (Oct 2026 to now) has no final low yet,
so it is excluded from near-low statistics and reported separately.
"""
import csv, io, json, math, os, statistics as st, time
from datetime import datetime, timezone
import requests

HERE = os.path.dirname(os.path.abspath(__file__))
UA = {"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124 Safari/537.36"}
YH = {"User-Agent": "Mozilla/5.0"}  # the header Yahoo accepted in research/mag7_rank
START = datetime(2007, 1, 1, tzinfo=timezone.utc)
STUDY_FROM = "2011-01-01"
ACKMAN = [  # from a fan video, unverified; weekend/evening posts use the prior close
    ("2020-03-18", "CNBC 'hell is coming' + buying"),
    ("2022-09-30", "Interactive Investor, about this date"),
    ("2025-04-04", "X post Sun Apr 6 (tariff crash)"),
    ("2026-03-27", "X post Sun Mar 29"),
    ("2026-11-20", "X post Sun Nov 22"),
    ("2026-12-16", "X post Wed Dec 16, 8:53 PM"),
]
log_rows = []


def log(phase, decision, why, evidence="", result=""):
    log_rows.append([datetime.now(timezone.utc).isoformat(timespec="seconds"), phase, decision, why, evidence, result])


def yahoo(tk):
    out = {}
    p1, now = int(START.timestamp()), int(time.time())
    while p1 < now:
        p2 = min(p1 + 3 * 365 * 86400, now)
        for base in ("query1", "query2"):
            try:
                r = requests.get(f"https://{base}.finance.yahoo.com/v8/finance/chart/{tk}"
                                 f"?interval=1d&period1={p1}&period2={p2}&events=div,split", headers=YH, timeout=25)
                res = (r.json().get("chart") or {}).get("result")
                if not res:
                    continue
                q = res[0]["indicators"]["quote"][0]
                adj = ((res[0]["indicators"].get("adjclose") or [{}])[0].get("adjclose")) or q["close"]
                for i, t in enumerate(res[0].get("timestamp") or []):
                    c = q["close"][i]
                    if c is None:
                        continue
                    d = datetime.fromtimestamp(t, tz=timezone.utc).date().isoformat()
                    out[d] = {"o": q["open"][i], "h": q["high"][i], "l": q["low"][i], "c": c,
                              "v": q["volume"][i], "a": adj[i] if i < len(adj) and adj[i] is not None else c}
                break
            except Exception:
                continue
        p1 = p2
        time.sleep(0.2)
    return out


def squeeze():
    try:
        r = requests.get("https://squeezemetrics.com/monitor/static/DIX.csv", headers=UA, timeout=30)
        if r.status_code != 200 or "dix" not in r.text[:200].lower():
            log("data", "DIX/GEX unavailable", f"HTTP {r.status_code}", r.text[:120].replace("\t", " ").replace("\n", " "), "dix45/gex_div skipped")
            return {}
        out = {}
        for row in csv.DictReader(io.StringIO(r.text)):
            try:
                out[row["date"]] = {"dix": float(row["dix"]), "gex": float(row["gex"])}
            except Exception:
                pass
        log("data", "DIX/GEX loaded", "SqueezeMetrics public CSV", f"{len(out)} rows, {min(out)} to {max(out)}", "")
        return out
    except Exception as e:
        log("data", "DIX/GEX unavailable", repr(e)[:150], "", "dix45/gex_div skipped")
        return {}


def rsi14(cl):
    g = l = 0.0
    for k in range(1, 15):
        d = cl[k] - cl[k - 1]; g += max(d, 0); l += max(-d, 0)
    g /= 14; l /= 14
    for k in range(15, len(cl)):
        d = cl[k] - cl[k - 1]
        g = (g * 13 + max(d, 0)) / 14; l = (l * 13 + max(-d, 0)) / 14
    return 100.0 if l == 0 else 100 - 100 / (1 + g / l)


def pctile(v, pop):
    pop = [x for x in pop if x is not None]
    if v is None or not pop:
        return None
    return round(100 * sum(x <= v for x in pop) / len(pop))


def main():
    spy, vix, vix3m, hyg, ief = (yahoo(t) for t in ("SPY", "^VIX", "^VIX3M", "HYG", "IEF"))
    sq = squeeze()
    log("data", "prices loaded", "Yahoo chart API",
        f"SPY {len(spy)} VIX {len(vix)} VIX3M {len(vix3m)} HYG {len(hyg)} IEF {len(ief)}", "")
    if min(len(spy), len(vix), len(vix3m), len(hyg), len(ief)) < 3000:
        log("data", "stopped", "a price series came back short or empty; results would be meaningless", "", "no results written")
        with open(os.path.join(HERE, "decision_log.tsv"), "a", newline="") as fh:
            csv.writer(fh, delimiter="\t").writerows(log_rows)
        raise SystemExit("price data missing")
    D = sorted(spy)
    n = len(D)
    A = [spy[d]["a"] for d in D]
    C = [spy[d]["c"] for d in D]; H = [spy[d]["h"] for d in D]; L = [spy[d]["l"] for d in D]
    V = [spy[d]["v"] or 0 for d in D]
    VX = [vix.get(d, {}).get("c") for d in D]
    VR = [(vix[d]["c"] / vix3m[d]["c"]) if d in vix and d in vix3m and vix3m[d]["c"] else None for d in D]
    CR = [(hyg[d]["a"] / ief[d]["a"]) if d in hyg and d in ief else None for d in D]
    DIX = [sq.get(d, {}).get("dix") for d in D]
    GEX = [sq.get(d, {}).get("gex") for d in D]

    f = []  # per-day features
    for i in range(n):
        if i < 260:
            f.append(None); continue
        hi = max(A[i - 251:i + 1])
        vol20 = st.mean(V[i - 20:i]) or 1
        rng = H[i] - L[i]
        crw = [x for x in CR[i - 19:i + 1] if x is not None]
        gw10 = [x for x in GEX[i - 9:i + 1] if x is not None]
        gw60 = [x for x in GEX[i - 59:i + 1] if x is not None]
        f.append({
            "dd": A[i] / hi - 1,
            "ret": A[i] / A[i - 1] - 1,
            "low_vs_prev": L[i] / C[i - 1] - 1,
            "volx": V[i] / vol20,
            "close_loc": (C[i] - L[i]) / rng if rng > 0 else None,
            "vix": VX[i],
            "vix_vix3m": VR[i],
            "vr_prior5_max": max([x for x in VR[i - 5:i] if x is not None], default=None),
            "credit_20d": (CR[i] / CR[i - 20] - 1) if CR[i] and CR[i - 20] else None,
            "credit_off_low": (CR[i] / min(crw) - 1) if CR[i] and crw else None,
            "spy_20d_low": A[i] <= min(A[i - 19:i + 1]),
            "near_20d_low": A[i] / min(A[i - 19:i + 1]) - 1 <= 0.02,
            "rsi": rsi14(A[i - 60:i + 1]),
            "dix": DIX[i],
            "gex": GEX[i],
            "gex_off_low_sd": ((GEX[i] - min(gw10)) / st.pstdev(gw60)) if GEX[i] is not None and len(gw60) > 20 and st.pstdev(gw60) else None,
        })

    SIG = {
        "cap": lambda x: x["volx"] >= 2 and x["ret"] <= -0.02,
        "vix_flip": lambda x: x["vr_prior5_max"] is not None and x["vix_vix3m"] is not None and x["vr_prior5_max"] > 1.05 and x["vix_vix3m"] < 1.0,
        "credit": lambda x: x["spy_20d_low"] and x["credit_off_low"] is not None and x["credit_off_low"] >= 0.005,
        "dix45": lambda x: x["dix"] is not None and x["dix"] >= 0.45,
        "gex_div": lambda x: x["near_20d_low"] and x["gex_off_low_sd"] is not None and x["gex_off_low_sd"] >= 0.5,
        "panic_rev": lambda x: x["low_vs_prev"] <= -0.02 and x["close_loc"] is not None and x["close_loc"] >= 0.7 and x["volx"] >= 1.5,
    }

    # Drawdown days and episodes (runs of dd <= -8%, gaps <= 20 sessions merged)
    dd_days = [i for i in range(n) if f[i] and D[i] >= STUDY_FROM and f[i]["dd"] <= -0.08]
    eps, cur = [], []
    for i in dd_days:
        if cur and i - cur[-1] > 20:
            eps.append(cur); cur = []
        cur.append(i)
    if cur:
        eps.append(cur)
    episodes = []
    for e in eps:
        lo = min(e, key=lambda k: A[k])
        open_ = e[-1] >= n - 15  # still running or too recent to know the low
        episodes.append({"start": D[e[0]], "end": D[e[-1]], "low_date": D[lo], "low_i": lo,
                         "max_dd": round(f[lo]["dd"] * 100, 1), "days": len(e), "open": open_, "idx": set(e)})
    ep_of = {}
    for k, ep in enumerate(episodes):
        for i in ep["idx"]:
            ep_of[i] = k
    log("setup", "episodes defined", "SPY 8%+ below 252-day high, runs merged across gaps <= 20 sessions",
        f"{len(episodes)} episodes since 2011 ({sum(e['open'] for e in episodes)} open)", "")

    raw = {s: [i for i in dd_days if fn(f[i])] for s, fn in SIG.items()}
    def any2(i):
        return sum(any(j in rawset[s] for j in range(i - 2, i + 1)) for s in SIG) >= 2
    rawset = {s: set(v) for s, v in raw.items()}
    raw["any2"] = [i for i in dd_days if any2(i)]

    def dedupe(ix):
        out, last = [], -99
        for i in ix:
            if i - last > 10:
                out.append(i); last = i
        return out

    def fwd(i, h):
        return A[i + h] / A[i] - 1 if i + h < n else None

    def metrics(ix, label):
        closed = [i for i in ix if not episodes[ep_of[i]]["open"]]
        near = [i for i in closed if abs(i - episodes[ep_of[i]]["low_i"]) <= 15 and A[i] / A[episodes[ep_of[i]]["low_i"]] - 1 <= 0.03]
        fd = [min(A[i:i + 61]) / A[i] - 1 for i in ix if i + 60 < n]
        out = {"label": label, "n_fires": len(ix),
               "episodes_fired": len({ep_of[i] for i in closed}),
               "near_low_pct": round(100 * len(near) / len(closed)) if closed else None,
               "further_drop_median": round(st.median(fd) * 100, 1) if fd else None,
               "further_drop_worst": round(min(fd) * 100, 1) if fd else None}
        for h in (20, 60, 120):
            r = [fwd(i, h) for i in ix if fwd(i, h) is not None]
            out[f"fwd{h}_median"] = round(st.median(r) * 100, 1) if r else None
            out[f"fwd{h}_pos_pct"] = round(100 * sum(x > 0 for x in r) / len(r)) if r else None
            out[f"fwd{h}_n"] = len(r)
        return out

    base = metrics(dd_days, "baseline: any drawdown day")
    results = {"baseline": base, "signals": {}}
    for s, ix in raw.items():
        fires = dedupe(ix)
        m = metrics(fires, s)
        if not fires:
            m["verdict"] = "never fired / no data"
        else:
            checks = {
                "fwd60": m["fwd60_median"] is not None and m["fwd60_median"] >= base["fwd60_median"] + 2.0,
                "near_low": (m["near_low_pct"] or 0) >= 40,
                "episodes": m["episodes_fired"] >= 6,
                "further_drop": m["further_drop_median"] is not None and m["further_drop_median"] >= base["further_drop_median"],
            }
            m["checks"] = checks
            m["verdict"] = "PASS" if all(checks.values()) else "fail: " + ", ".join(k for k, v in checks.items() if not v)
        m["fire_dates"] = [D[i] for i in fires]
        m["open_episode_fires"] = [D[i] for i in fires if episodes[ep_of[i]]["open"]]
        results["signals"][s] = m
        log("signal", s, "preregistered bar vs baseline", json.dumps({k: m.get(k) for k in ("n_fires", "episodes_fired", "near_low_pct", "fwd60_median", "further_drop_median")}), m["verdict"])

    # Coverage: how many closed episodes had a fire within 15 sessions before/after the low
    for s, m in results["signals"].items():
        fi = [D.index(d) for d in m["fire_dates"]]
        closed_eps = [e for e in episodes if not e["open"]]
        hit = sum(any(abs(i - e["low_i"]) <= 15 and A[i] / A[e["low_i"]] - 1 <= 0.03 for i in fi) for e in closed_eps)
        m["episodes_low_caught"] = f"{hit}/{len(closed_eps)}"

    # Ackman fingerprint
    keys = ["dd", "volx", "ret", "close_loc", "vix", "vix_vix3m", "credit_20d", "rsi", "dix", "gex", "gex_off_low_sd"]
    pop = {k: [f[i][k] for i in dd_days] for k in keys}
    finger = []
    for d, note in ACKMAN:
        if d not in D:
            finger.append({"date": d, "note": note, "missing": True}); continue
        i = D.index(d); x = f[i]
        row = {"date": d, "note": note, "fired": [s for s in SIG if SIG[s](x)] + (["any2"] if any2(i) else [])}
        for k in keys:
            v = x[k]
            row[k] = None if v is None else round(v * 100, 1) if k in ("dd", "ret", "credit_20d", "dix") else round(v, 2)
            row[k + "_pct"] = pctile(v, pop[k])
        for h in (20, 60):
            r = fwd(i, h); row[f"fwd{h}"] = None if r is None else round(r * 100, 1)
        lo_ahead = min(A[i:i + 31]) / A[i] - 1
        row["further_drop_30d"] = round(lo_ahead * 100, 1)
        finger.append(row)
    # what share of all drawdown days look like his dates on each feature (top/bottom decile)
    results.update({
        "built": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "rows": {"SPY": len(spy), "VIX3M": len(vix3m), "HYG": len(hyg), "squeeze": len(sq)},
        "n_drawdown_days": len(dd_days),
        "episodes": [{k: v for k, v in e.items() if k not in ("idx", "low_i")} for e in episodes],
        "ackman": finger,
    })
    with open(os.path.join(HERE, "results.json"), "w") as fh:
        json.dump(results, fh, indent=1)
    path = os.path.join(HERE, "decision_log.tsv")
    new = not os.path.exists(path)
    with open(path, "a", newline="") as fh:
        w = csv.writer(fh, delimiter="\t")
        if new:
            w.writerow(["ts", "phase", "decision", "why", "evidence", "result"])
        w.writerows(log_rows)
    print(json.dumps({"baseline": base, "signals": {s: {k: m[k] for k in ("n_fires", "episodes_fired", "episodes_low_caught", "near_low_pct", "fwd60_median", "further_drop_median", "verdict")} for s, m in results["signals"].items()}}, indent=1))


if __name__ == "__main__":
    main()
