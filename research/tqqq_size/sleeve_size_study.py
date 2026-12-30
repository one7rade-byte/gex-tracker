"""B2 (2026-12-30): best TQQQ sleeve size under a livable drawdown. See DEFINITIONS.md."""
import json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "tqqq_sleeve"))
import sleeve_rebalance_study as B  # noqa: E402

W = [0.0, 0.05, 0.10, 0.15, 0.20, 0.25, 0.33, 0.50]
END = "2026-12-24"


def episodes(D, S, s0, e):
    eps, pk, pki, i = [], S[s0], s0, s0 + 1
    while i <= e:
        if S[i] >= pk:
            pk, pki = S[i], i
            i += 1
            continue
        # in a drawdown from pk: find next new high
        j, lo, loi = i, S[i], i
        while j <= e and S[j] < pk:
            if S[j] < lo:
                lo, loi = S[j], j
            j += 1
        if lo / pk - 1 <= -0.15:
            eps.append({"peak": pki, "trough": loi, "rec": min(j, e), "recovered": j <= e,
                        "spy_dd": lo / pk - 1})
        if j > e:
            break
        pk, pki, i = S[j], j, j + 1
    return eps


def dd_in(vals_by_idx, a, b):
    peak, m = None, 0.0
    for k in range(a, b + 1):
        v = vals_by_idx.get(k)
        if v is None:
            continue
        peak = v if peak is None else max(peak, v)
        m = min(m, v / peak - 1)
    return m


def curve_idx(D, s, res):
    out = {s: 1.0}
    pos = {d: k for k, d in enumerate(D)}
    for d, v in res["curve"]:
        out[pos[d]] = v
    return out


def main():
    D, Q, S, y, T = B.load()
    SIM = B.tqqq_sim_rets(Q, y)
    REAL = B.real_rets(T)
    SIMX = [r - 0.01 / 252 if k else r for k, r in enumerate(SIM)]
    e = B.idx(D, END)
    if D[e] != END:
        e -= 1
    paths = {"P1999": (B.idx(D, "1999-03-10"), SIM), "P2000": (B.idx(D, "2000-01-03"), SIM),
             "P2010": (B.idx(D, "2010-02-11"), REAL), "P1999_costx": (B.idx(D, "1999-03-10"), SIMX)}
    EPS = episodes(D, S, paths["P1999"][0], e)
    ep_out = [{"peak": D[x["peak"]], "trough": D[x["trough"]], "rec": D[x["rec"]], "recovered": x["recovered"],
               "spy_dd": round(x["spy_dd"], 4)} for x in EPS]
    spy_curve = {k: S[k] for k in range(len(S))}
    out = {"end": D[e], "episodes": ep_out, "paths": {}, "fresh": {}, "rolling": {}, "loo": {}}

    for pname, (s, TR) in paths.items():
        bench = {"SPY": B.bh(S, D, s, e), "QQQ": B.bh(Q, D, s, e)}
        eps = [x for x in EPS if x["peak"] >= s]
        spy_ep = {}
        for x in eps:
            a = max(s, x["peak"] - 63)
            spy_ep[D[x["peak"]]] = dd_in(spy_curve, a, x["rec"])
        rows = []
        for core in ("spy", "qqq"):
            for rule in ("hold", "annual"):
                for exe in ("same", "next"):
                    if rule == "hold" and exe == "next":
                        continue
                    for w in W:
                        r = B.run(D, Q, S, y, TR, s, e, w, rule, core=core, exe=exe)
                        ci = curve_idx(D, s, r)
                        epd = {}
                        for x in eps:
                            a = max(s, x["peak"] - 63)
                            epd[D[x["peak"]]] = round(dd_in(ci, a, x["rec"]), 4)
                        rows.append({"core": core, "rule": rule, "exe": exe, "w": w,
                                     "end": round(r["end"], 3), "end_at": round(r["end_after_tax"], 3),
                                     "cagr": round(r["cagr"], 4), "cagr_at": round(r["cagr_after_tax"], 4),
                                     "maxdd": round(r["maxdd"], 4), "maxdd_day": r["maxdd_day"],
                                     "n_trades": len(r["trades"]), "ep_dd": epd})
        # max livable w
        liv = {}
        for tol in (0.05, 0.10, 0.15):
            for core in ("spy", "qqq"):
                for rule, exe in (("hold", "same"), ("annual", "same"), ("annual", "next")):
                    best = None
                    for w in W:
                        rr = next(x for x in rows if x["core"] == core and x["rule"] == rule and x["exe"] == exe and x["w"] == w)
                        ok = all(rr["ep_dd"][p] >= spy_ep[p] - tol for p in spy_ep)
                        if ok:
                            best = w
                        else:
                            break
                    liv[f"tol{tol}|{core}|{rule}|{exe}"] = best
        abs22 = {}
        p22 = next((p for p in spy_ep if p.startswith("2022")), None)
        if p22:
            for core in ("spy", "qqq"):
                for rule, exe in (("hold", "same"), ("annual", "same"), ("annual", "next")):
                    best = None
                    for w in W:
                        rr = next(x for x in rows if x["core"] == core and x["rule"] == rule and x["exe"] == exe and x["w"] == w)
                        if rr["ep_dd"][p22] >= -0.35:
                            best = w
                        else:
                            break
                    abs22[f"{core}|{rule}|{exe}"] = best
        out["paths"][pname] = {"start": D[s], "bench": {k: {kk: round(vv, 4) for kk, vv in v.items()} for k, v in bench.items()},
                               "spy_ep_dd": {k: round(v, 4) for k, v in spy_ep.items()},
                               "rows": rows, "max_livable_w": liv, "abs_2022_35": abs22}
        if pname == "P1999":
            for x in eps:
                keep = {p: v for p, v in spy_ep.items() if p != D[x["peak"]]}
                res = {}
                for core in ("spy", "qqq"):
                    for rule, exe in (("hold", "same"), ("annual", "same"), ("annual", "next")):
                        best = None
                        for w in W:
                            rr = next(z for z in rows if z["core"] == core and z["rule"] == rule and z["exe"] == exe and z["w"] == w)
                            if all(rr["ep_dd"][p] >= keep[p] - 0.10 for p in keep):
                                best = w
                            else:
                                break
                        res[f"{core}|{rule}|{exe}"] = best
                out["loo"][D[x["peak"]]] = res

    # fresh start at each episode peak
    for x in EPS:
        s, b = x["peak"], x["rec"]
        spyd = dd_in(spy_curve, s, b)
        recs = {"spy_dd": round(spyd, 4), "rows": []}
        for src, TR in (("sim", SIM), ("real", REAL)):
            if src == "real" and T[s] is None:
                continue
            for core in ("spy", "qqq"):
                for rule in ("hold", "annual"):
                    for w in W:
                        r = B.run(D, Q, S, y, TR, s, b, w, rule, core=core, exe="same")
                        ci = curve_idx(D, s, r)
                        recs["rows"].append({"src": src, "core": core, "rule": rule, "w": w,
                                             "dd": round(dd_in(ci, s, b), 4), "end": round(r["end"], 4),
                                             "spy_end": round(S[b] / S[s], 4)})
        out["fresh"][D[s]] = recs

    # rolling 10y windows, sim
    starts = []
    for yr in range(2000, 2017):
        si = B.idx(D, f"{yr}-01-01")
        ei = B.idx(D, f"{yr + 10}-01-01") - 1
        starts.append((yr, si, min(ei, e)))
    for core in ("spy", "qqq"):
        for rule in ("hold", "annual"):
            for w in W:
                beats, ratios, worst = 0, [], 0.0
                for yr, si, ei in starts:
                    r = B.run(D, Q, S, y, SIM, si, ei, w, rule, core=core, exe="same")
                    spy = S[ei] / S[si]
                    beats += r["end"] > spy * (1 + 1e-9)
                    ratios.append(r["end"] / spy)
                    worst = min(worst, r["maxdd"])
                ratios.sort()
                out["rolling"][f"{core}|{rule}|{w}"] = {"beats_spy": beats, "n": len(starts),
                                                        "median_ratio": round(ratios[len(ratios) // 2], 3),
                                                        "min_ratio": round(ratios[0], 3), "worst_dd": round(worst, 4)}
    json.dump(out, open(os.path.join(HERE, "results.json"), "w"), indent=1)
    print("episodes", json.dumps(ep_out, indent=0))


if __name__ == "__main__":
    main()
