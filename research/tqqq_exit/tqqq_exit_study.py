"""When to rotate TQQQ back into the index (2026-12-25).

Simon's plan: buy TQQQ in deep drops (entry rule in quick_action.tqqq_read),
then once prices recover, rotate into the index (QQQ) so the next crash hurts
less, and repeat. This compares exit rules for every past TQQQ entry since
1999 (5 entries: 2000, 2018, 2020, 2022, 2025).

TQQQ is simulated from QQQ closes in flow_history.csv: 3x the daily return
minus 0.95%/yr (fee). Real TQQQ also pays borrowing costs, so this flatters
holding TQQQ slightly. After an exit, the money sits in QQQ to the end of data.

Exit rules
  hold      : never rotate
  ath       : rotate when QQQ closes at/above the high it had before the drop
  ath_m5    : rotate when QQQ is back within 5% of that high
  double    : rotate when the TQQQ position is up 100%
  12m       : rotate 252 sessions after entry
Each entry is $1. Output per rule and entry: value at the end of data, worst
drop of the position from its peak after entry, and the exit date.
"""
import csv, json, os

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))


def load():
    rows = [r for r in csv.DictReader(open(os.path.join(ROOT, "flow_history.csv"))) if r.get("qqq")]
    return ([r["date"] for r in rows], [float(r["qqq"]) for r in rows], {r["date"]: float(r["vix"]) if r.get("vix") else None for r in rows})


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


def entries(D, C, V, R):
    """First trigger close in each QQQ drawdown episode (same rule as tqqq_read)."""
    out, ath_i, armed = [], 0, True
    for i in range(1, len(C)):
        if C[i] >= C[ath_i]:
            ath_i, armed = i, True
            continue
        dd = C[i] / C[ath_i] - 1
        if armed and (dd <= -0.20 or (dd <= -0.15 and R[i] is not None and R[i] < 30 and (V.get(D[i]) or 0) > 30)):
            out.append((i, ath_i)); armed = False
    return out


def run(D, C, i0, ath_i, rule):
    fee = 0.0095 / 252
    t, q, in_t, peak, worst, exit_d = 1.0, 0.0, True, 1.0, 0.0, None
    for k in range(i0 + 1, len(C)):
        r = C[k] / C[k - 1] - 1
        if in_t:
            t *= max(0.0, 1 + 3 * r - fee)
        else:
            q *= 1 + r
        v = t if in_t else q
        peak = max(peak, v); worst = min(worst, v / peak - 1)
        if in_t and (
            (rule == "ath" and C[k] >= C[ath_i]) or
            (rule == "ath_m5" and C[k] >= C[ath_i] * 0.95) or
            (rule == "double" and t >= 2.0) or
            (rule == "12m" and k - i0 >= 252)):
            q, in_t, exit_d = t, False, D[k]
    return {"end_value": round(t if in_t else q, 2), "worst_drop_pct": round(worst * 100, 1), "exit": exit_d}


def main():
    D, C, V = load()
    R = wilder(C)
    ents = entries(D, C, V, R)
    res = {"data": f"{D[0]} to {D[-1]}", "entries": [D[i] for i, _ in ents], "rules": {}}
    for rule in ("hold", "ath", "ath_m5", "double", "12m"):
        per = {D[i]: run(D, C, i, a, rule) for i, a in ents}
        res["rules"][rule] = {"per_entry": per, "total_end_value": round(sum(p["end_value"] for p in per.values()), 2),
                              "worst_drop_pct": min(p["worst_drop_pct"] for p in per.values())}
    json.dump(res, open(os.path.join(HERE, "results.json"), "w"), indent=1)
    print(res["data"], "entries:", res["entries"])
    for rule, m in res["rules"].items():
        cells = "  ".join(f"{d[:7]}: ${p['end_value']:>6} (worst {p['worst_drop_pct']:>6}%, exit {p['exit'] or '-'})" for d, p in m["per_entry"].items())
        print(f"{rule:7s} total ${m['total_end_value']:>7} | {cells}")


if __name__ == "__main__":
    main()


def cycle(D, C, ents, start_i, rule):
    """One pot: TQQQ at each entry trigger, rotate to QQQ by `rule`, back to TQQQ at the next trigger."""
    fee = 0.0095 / 252
    trig = {i: a for i, a in ents if i >= start_i}
    v, in_t, cur_ath, cur_i0, peak, worst, swaps = 1.0, False, None, None, 1.0, 0.0, []
    for k in range(start_i + 1, len(C)):
        r = C[k] / C[k - 1] - 1
        v *= max(0.0, 1 + 3 * r - fee) if in_t else 1 + r
        peak = max(peak, v); worst = min(worst, v / peak - 1)
        if not in_t and k in trig:
            in_t, cur_ath, cur_i0, t0 = True, trig[k], k, v; swaps.append(("TQQQ", D[k]))
        elif in_t and rule != "hold" and (
            (rule == "ath" and C[k] >= C[cur_ath]) or
            (rule == "double" and v >= 2 * t0) or
            (rule == "12m" and k - cur_i0 >= 252)):
            in_t = False; swaps.append(("QQQ", D[k]))
    return {"end_value": round(v, 2), "worst_drop_pct": round(worst * 100, 1), "swaps": swaps}


def main_cycle():
    D, C, V = load()
    R = wilder(C)
    ents = entries(D, C, V, R)
    out = {}
    for start in ("2010-01-04", "2000-01-03"):
        s = next(i for i, d in enumerate(D) if d >= start)
        # QQQ only, and a pot already in QQQ that cycles into TQQQ at triggers
        qqq = C[-1] / C[s]
        pk, w = C[s], 0.0
        for k in range(s, len(C)):
            pk = max(pk, C[k]); w = min(w, C[k] / pk - 1)
        out[start] = {"qqq_only": {"end_value": round(qqq, 2), "worst_drop_pct": round(w * 100, 1)},
                      **{f"cycle_{r}": cycle(D, C, ents, s, r) for r in ("hold", "ath", "double", "12m")}}
    json.dump(out, open(os.path.join(HERE, "cycle_results.json"), "w"), indent=1)
    for start, m in out.items():
        print("start", start)
        for k, x in m.items():
            print(f"  {k:13s} ${x['end_value']:>7}  worst {x['worst_drop_pct']:>6}%  " + (" ".join(f"{a}@{b}" for a, b in x.get("swaps", []))))


if __name__ == "__main__" and os.environ.get("CYCLE"):
    main_cycle()
