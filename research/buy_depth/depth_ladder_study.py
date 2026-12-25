"""Buy more at a bigger discount? (2026-12-25)

Compares the current buy plan with depth-based ladders on every SPY drop of
8%+ from an all-time closing high since 1995 (deep_history_backtest_log.csv,
spy_close). Each buy is one unit unless the plan says more.

Plans
  current : Buy 1 at -8%; Buy 2 at a second leg (close 5% under the first
            RSI<30 close); Buy 3 at -25% or 5 closes above the 50-day after Buy 2
  d3      : -8% / -15% / -25%, 1 unit each
  d4      : -8% / -12% / -18% / -25%, 1 unit each
  d3_up   : -8% x1, -15% x2, -25% x3 (bigger buys at bigger discounts)

Metrics: units bought; average discount of the units vs the high; 12-month
(252-day) return per unit (mean, median, % positive); how much went in during
mild drops (max drawdown < 20%) vs deep ones; total gain (units x return).
"""
import csv, json, os, statistics as st

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))


def load():
    rows = list(csv.DictReader(open(os.path.join(ROOT, "deep_history_backtest_log.csv"))))
    D = [r["date"] for r in rows]; C = [float(r["spy_close"]) for r in rows]
    # extend with flow_history closes after the deep history ends
    fh = [(r["date"], r["spy"]) for r in csv.DictReader(open(os.path.join(ROOT, "flow_history.csv"))) if r.get("spy")]
    last = D[-1]
    for d, c in fh:
        if d > last:
            D.append(d); C.append(float(c))
    return D, C


def wilder(C, n=14):
    R = [None] * len(C)
    g = sum(max(C[i] - C[i - 1], 0) for i in range(1, n + 1)) / n
    l = sum(max(C[i - 1] - C[i], 0) for i in range(1, n + 1)) / n
    R[n] = 100 - 100 / (1 + g / l) if l else 100
    for i in range(n + 1, len(C)):
        d = C[i] - C[i - 1]
        g, l = (g * (n - 1) + max(d, 0)) / n, (l * (n - 1) + max(-d, 0)) / n
        R[i] = 100 - 100 / (1 + g / l) if l else 100
    return R


def episodes(C):
    out, ath_i, i = [], 0, 0
    while i < len(C):
        if C[i] >= C[ath_i]:
            ath_i = i; i += 1; continue
        j = i
        while j < len(C) and C[j] < C[ath_i]:
            j += 1
        seg = range(ath_i, j)
        lo = min(seg, key=lambda k: C[k])
        if C[lo] / C[ath_i] - 1 <= -0.08:
            out.append({"ath_i": ath_i, "end_i": j, "low_i": lo, "max_dd": C[lo] / C[ath_i] - 1, "open": j >= len(C)})
        i = j
    return out


def buys(plan, ep, C, R, ma50):
    a, e = ep["ath_i"], ep["end_i"]; ath = C[a]
    hit = lambda lvl, start=a: next((k for k in range(start, e) if C[k] <= ath * (1 + lvl)), None)
    if plan == "current":
        b = []
        i1 = hit(-0.08)
        if i1 is not None: b.append((i1, 1))
        ios = next((k for k in range(a, e) if R[k] is not None and R[k] < 30), None)
        i2 = next((k for k in range(ios, e) if C[k] <= C[ios] * 0.95), None) if ios is not None else None
        if i2 is not None:
            b.append((i2, 1))
            i3 = next((k for k in range(i2 + 5, e) if C[k] <= ath * 0.75 or
                       all(ma50[j] and C[j] > ma50[j] for j in range(k - 4, k + 1))), None)
            if i3 is not None: b.append((i3, 1))
        return b
    levels = {"d3": [(-0.08, 1), (-0.15, 1), (-0.25, 1)],
              "d4": [(-0.08, 1), (-0.12, 1), (-0.18, 1), (-0.25, 1)],
              "d3_up": [(-0.08, 1), (-0.15, 2), (-0.25, 3)]}[plan]
    return [(k, u) for lvl, u in levels for k in [hit(lvl)] if k is not None]


def main():
    D, C = load()
    R = wilder(C)
    ma50 = [sum(C[i - 49:i + 1]) / 50 if i >= 49 else None for i in range(len(C))]
    eps = episodes(C)
    res = {"data": f"{D[0]} to {D[-1]}", "episodes": [], "plans": {}}
    for ep in eps:
        res["episodes"].append({"high": D[ep["ath_i"]], "low": D[ep["low_i"]], "max_dd_pct": round(ep["max_dd"] * 100, 1), "open": ep["open"]})
    for plan in ("current", "d3", "d4", "d3_up"):
        units, rets, disc, mild_u, deep_u, gain, lst = 0, [], [], 0, 0, 0.0, []
        for ep in eps:
            bb = buys(plan, ep, C, R, ma50)
            for k, u in bb:
                lst.append({"date": D[k], "units": u, "discount_pct": round((C[k] / C[ep["ath_i"]] - 1) * 100, 1)})
                if k + 252 >= len(C):
                    continue
                r = C[k + 252] / C[k] - 1
                units += u; rets += [r] * u; disc += [C[k] / C[ep["ath_i"]] - 1] * u; gain += u * r
                if ep["max_dd"] > -0.20: mild_u += u
                else: deep_u += u
        res["plans"][plan] = {
            "units_with_12m_outcome": units,
            "avg_discount_pct": round(st.mean(disc) * 100, 1),
            "ret12m_mean_pct": round(st.mean(rets) * 100, 1),
            "ret12m_median_pct": round(st.median(rets) * 100, 1),
            "ret12m_positive_pct": round(100 * sum(x > 0 for x in rets) / len(rets)),
            "units_in_mild_drops": mild_u, "units_in_deep_drops": deep_u,
            "total_gain_units": round(gain, 2),
            "buys": lst,
        }
    json.dump(res, open(os.path.join(HERE, "results.json"), "w"), indent=1)
    print(res["data"], len(eps), "episodes,", sum(e["max_dd"] <= -0.2 for e in eps), "deep (20%+)")
    for p, m in res["plans"].items():
        print(f"{p:8s} units {m['units_with_12m_outcome']:3d} (mild {m['units_in_mild_drops']}, deep {m['units_in_deep_drops']})"
              f" | avg discount {m['avg_discount_pct']:6.1f}% | 12m mean {m['ret12m_mean_pct']:+5.1f}% median {m['ret12m_median_pct']:+5.1f}% pos {m['ret12m_positive_pct']}%"
              f" | total gain {m['total_gain_units']:+.2f} units")


if __name__ == "__main__":
    main()
