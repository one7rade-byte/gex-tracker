"""B1 (2026-12-26): TQQQ sleeve rebalance vs hold.

Portfolio = TQQQ sleeve (target weight w) + index core (QQQ, or SPY as a variant).
Rules (checked at each close):
  hold        : buy once, never touch
  trim_m      : when sleeve weight >= m*w, sell TQQQ back to w, proceeds into the core (one-way)
  band_m      : trim_m plus top-up: when sleeve weight <= w/m, sell core to bring TQQQ back to w
  annual      : first session of each year, rebalance to w both ways
Execution: "same" = at the close that triggered; "next" = at the next session's close
(weights re-checked then; rebalance to w at that close).
Benchmarks: SPY buy-and-hold, QQQ buy-and-hold.

Data (all price-only, no dividends, consistently):
  flow_history.csv     : QQQ / SPY closes, QQQ from 1999-03-10
  yield_curve.csv      : 3-month Treasury yield (y3m), previous-day value used
  tqqq_tradingview.csv : real TQQQ closes (split-adjusted only), 2010-02-11..
TQQQ model ("sim"): daily 3*r_QQQ - (0.0095 + 2*y3m/100)/252, floored at -100%.
"real": actual TQQQ closes (2010-02-11+). Real TQQQ includes the fund's own
dividend/borrow economics; QQQ/SPY here are price-only, so the real-TQQQ runs
favour the sleeve by about 3x minus 1x QQQ's dividend yield on the sleeve vs
nothing on the core. Reported separately for that reason.

Tax (taxable account): FIFO lots per asset; realized gains taxed at sale,
short-term (lot held < 252 sessions) 35%, long-term 15%; realized losses bank and offset later
gains; tax comes out of the sale proceeds. At the end everything is liquidated at the
same rules (after-tax end value). Roth = pre-tax numbers.
"""
import csv, json, os, sys, datetime as dt

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
FEE = 0.0095
ST, LT = 0.35, 0.15


def load():
    fh = [r for r in csv.DictReader(open(os.path.join(ROOT, "flow_history.csv"))) if r.get("qqq") and r.get("spy")]
    yc = {r["date"]: float(r["y3m"]) for r in csv.DictReader(open(os.path.join(ROOT, "yield_curve.csv"))) if r.get("y3m")}
    tv = {r["date"]: float(r["tqqq_close_tv"]) for r in csv.DictReader(open(os.path.join(HERE, "tqqq_tradingview.csv")))}
    D = [r["date"] for r in fh]
    Q = [float(r["qqq"]) for r in fh]
    S = [float(r["spy"]) for r in fh]
    y, last = [], None
    for d in D:
        last = yc.get(d, last)
        y.append(last)
    T = [tv.get(d) for d in D]
    return D, Q, S, y, T


def tqqq_sim_rets(Q, y):
    R = [0.0]
    for k in range(1, len(Q)):
        r = Q[k] / Q[k - 1] - 1
        R.append(max(-1.0, 3 * r - (FEE + 2 * (y[k - 1] or 0) / 100) / 252))
    return R


def real_rets(T):
    R = [None]
    for k in range(1, len(T)):
        R.append(T[k] / T[k - 1] - 1 if T[k] is not None and T[k - 1] is not None else None)
    return R


class Book:
    """Two assets, FIFO lots, taxable bookkeeping."""

    def __init__(self, day, tval, cval):
        self.v = [tval, cval]                      # market values
        self.lots = [[[day, tval, tval]], [[day, cval, cval]]]  # [day, basis, value]
        self.bank = 0.0                            # loss carryforward (positive number)
        self.taxpaid = 0.0

    def grow(self, i, r):
        self.v[i] *= 1 + r
        for l in self.lots[i]:
            l[2] *= 1 + r

    def _tax(self, gain_st, gain_lt):
        # net with loss bank; losses inside the sale also go to the bank
        g = []
        for amt, rate in ((gain_st, ST), (gain_lt, LT)):
            g.append([amt, rate])
        for item in g:
            if item[0] < 0:
                self.bank += -item[0]; item[0] = 0.0
        tax = 0.0
        for item in g:  # use bank against ST first (more valuable)
            use = min(self.bank, item[0]); item[0] -= use; self.bank -= use
            tax += item[0] * item[1]
        return tax

    def sell(self, i, amount, day_idx, taxable=True):
        amount = min(amount, self.v[i])
        st = lt = 0.0
        left = amount
        while left > 1e-12 and self.lots[i]:
            l = self.lots[i][0]
            take = min(left, l[2])
            frac = take / l[2] if l[2] > 0 else 1.0
            basis = l[1] * frac
            if day_idx - l[0] < 252:
                st += take - basis
            else:
                lt += take - basis
            l[1] -= basis; l[2] -= take; left -= take
            if l[2] <= 1e-12:
                self.lots[i].pop(0)
        self.v[i] -= amount
        tax = self._tax(st, lt) if taxable else 0.0
        self.taxpaid += tax
        return amount - tax

    def buy(self, i, amount, day_idx):
        self.v[i] += amount
        self.lots[i].append([day_idx, amount, amount])

    def liquidate(self, day_idx):
        out = 0.0
        for i in (0, 1):
            out += self.sell(i, self.v[i], day_idx)
        return out


def run(D, Q, S, y, TR, s, e, w, rule, m=1.5, core="qqq", exe="same", skip=()):
    """Returns dict. TR = TQQQ daily returns list (sim or real)."""
    CR = [None] + [(Q if core == "qqq" else S)[k] / (Q if core == "qqq" else S)[k - 1] - 1 for k in range(1, len(Q))]
    pre = Book(s, w, 1 - w)
    tax = Book(s, w, 1 - w)
    peak, mdd, mdd_day, trades, pending = 1.0, 0.0, None, [], False
    trim_count = 0
    armed = True     # used only when a trade is skipped (leave-one-trade-out)
    curve = []
    for k in range(s + 1, e + 1):
        for b in (pre, tax):
            b.grow(0, TR[k]); b.grow(1, CR[k])
        tot = pre.v[0] + pre.v[1]
        if tot > peak:
            peak = tot
        if tot / peak - 1 < mdd:
            mdd, mdd_day = tot / peak - 1, D[k]
        curve.append((D[k], tot))

        def want(book):
            t = book.v[0] + book.v[1]
            wt = book.v[0] / t if t > 0 else 0
            if rule.startswith("trim") or rule.startswith("band"):
                if wt >= m * w:
                    return "trim"
                if rule.startswith("band") and wt <= w / m:
                    return "topup"
            if rule == "annual" and D[k][:4] != D[k - 1][:4]:
                return "trim" if wt > w else "topup"
            return None

        act = want(pre)
        if not armed:
            wt_now = pre.v[0] / (pre.v[0] + pre.v[1])
            if wt_now <= w:
                armed = True       # re-arm only once the sleeve is back at/below target (audit fix 2026-12-26)
            act = None
        if exe == "next":
            if pending:          # signal seen at yesterday's close: rebalance to w at today's close
                act = "trim" if pre.v[0] / (pre.v[0] + pre.v[1]) > w else "topup"
                pending = False
            elif act is not None:
                pending = True
                act = None
        if act is not None:
            trim_count += 1
            if trim_count in skip:
                armed = False      # skip this whole crossing, not just one day
                continue
            for b, taxable in ((pre, False), (tax, True)):
                t = b.v[0] + b.v[1]
                if b.v[0] > w * t:
                    amt = b.v[0] - w * t
                    net = b.sell(0, amt, k, taxable)
                    b.buy(1, net, k)
                else:
                    amt = w * t - b.v[0]
                    # tax on selling core reduces what reaches TQQQ
                    net = b.sell(1, amt, k, taxable)
                    b.buy(0, net, k)
            trades.append((D[k], act, round(pre.v[0] + pre.v[1], 3)))
    end_pre = pre.v[0] + pre.v[1]
    end_tax = tax.liquidate(e)
    yrs = (dt.date.fromisoformat(D[e]) - dt.date.fromisoformat(D[s])).days / 365.25
    return {"end": end_pre, "end_after_tax": end_tax, "cagr": end_pre ** (1 / yrs) - 1,
            "cagr_after_tax": end_tax ** (1 / yrs) - 1, "maxdd": mdd, "maxdd_day": mdd_day,
            "trades": trades, "tax_paid_during": tax.taxpaid, "curve": curve, "years": yrs}


def bh(P, D, s, e):
    peak, mdd = P[s], 0.0
    for k in range(s, e + 1):
        peak = max(peak, P[k]); mdd = min(mdd, P[k] / peak - 1)
    end = P[e] / P[s]
    yrs = (dt.date.fromisoformat(D[e]) - dt.date.fromisoformat(D[s])).days / 365.25
    gain = end - 1
    after = end - max(0, gain) * LT
    return {"end": end, "cagr": end ** (1 / yrs) - 1, "maxdd": mdd, "end_after_tax": after,
            "cagr_after_tax": after ** (1 / yrs) - 1}


def window_dd(curve, a, b):
    vals = [v for d, v in curve if a <= d <= b]
    pre = [v for d, v in curve if d < a]
    if not vals:
        return None
    peak = max(pre) if pre else vals[0]
    mdd = 0.0
    for v in vals:
        peak = max(peak, v); mdd = min(mdd, v / peak - 1)
    return mdd


def idx(D, d):
    return next(i for i, x in enumerate(D) if x >= d)


def fmt(r):
    return {k: (round(v, 4) if isinstance(v, float) else v) for k, v in r.items() if k not in ("curve",)}


def main():
    D, Q, S, y, T = load()
    SIM = tqqq_sim_rets(Q, y)
    REAL = real_rets(T)
    e = len(D) - 1
    out = {"data_end": D[e]}

    # 0. model check vs real TQQQ
    s10 = next(i for i, t in enumerate(T) if t is not None)
    simv = 1.0
    yearly = {}
    for k in range(s10 + 1, e + 1):
        simv *= 1 + SIM[k]
    realv = T[e] / T[s10]
    yrs = (dt.date.fromisoformat(D[e]) - dt.date.fromisoformat(D[s10])).days / 365.25
    out["model_check"] = {"start": D[s10], "sim_mult": round(simv, 2), "real_mult": round(realv, 2),
                          "sim_cagr": round(simv ** (1 / yrs) - 1, 4), "real_cagr": round(realv ** (1 / yrs) - 1, 4)}
    by = {}
    for k in range(s10 + 1, e + 1):
        yr = D[k][:4]
        a = by.setdefault(yr, [1.0, 1.0])
        a[0] *= 1 + SIM[k]; a[1] *= 1 + REAL[k]
    out["model_check"]["by_year_sim_minus_real_pp"] = {yr: round((a[0] - a[1]) * 100, 1) for yr, a in by.items()}

    starts = {"1999-03-10": "sim", "2000-01-03": "sim", "2010-02-11": "both"}
    rules = [("hold", 1.5), ("trim", 1.25), ("trim", 1.5), ("trim", 1.75), ("trim", 2.0),
             ("band", 1.5), ("annual", 1.5)]
    eras = {"2000-02": ("2000-03-10", "2002-12-31"), "2008": ("2007-10-01", "2009-03-31"),
            "2020": ("2020-02-01", "2020-04-30"), "2022": ("2021-11-01", "2022-12-31"),
            "2025": ("2025-01-01", "2025-06-30"), "2026": ("2026-09-01", D[e])}
    res = {}
    for sd, kinds in starts.items():
        s = idx(D, sd)
        res[sd] = {"SPY": fmt(bh(S, D, s, e)), "QQQ": fmt(bh(Q, D, s, e))}
        for kind in (["sim", "real"] if kinds == "both" else ["sim"]):
            TR = SIM if kind == "sim" else REAL
            for core in ("qqq", "spy"):
                for w in (0.20, 0.33, 0.50, 1.0):
                    for rule, m in rules:
                        if w == 1.0 and rule != "hold":
                            continue
                        for exe in ("same", "next"):
                            if rule == "hold" and exe == "next":
                                continue
                            key = f"{kind}|{core}|w{int(w*100)}|{rule}{'' if rule in ('hold','annual') else m}|{exe}"
                            r = run(D, Q, S, y, TR, s, e, w, rule, m, core, exe)
                            rr = fmt(r)
                            rr["n_trades"] = len(r["trades"])
                            rr["trades"] = r["trades"] if len(r["trades"]) <= 40 else r["trades"][:40]
                            rr["era_dd"] = {n: (round(window_dd(r["curve"], a, b), 4) if window_dd(r["curve"], a, b) is not None else None)
                                            for n, (a, b) in eras.items() if a >= sd}
                            res[sd][key] = rr
    out["runs"] = res

    # leave-one-trade-out for the headline rule (trim 1.5, w33, qqq core, same close)
    loo = {}
    for sd, kind in (("2010-02-11", "real"), ("2010-02-11", "sim"), ("1999-03-10", "sim")):
        s = idx(D, sd)
        TR = SIM if kind == "sim" else REAL
        base = run(D, Q, S, y, TR, s, e, 0.33, "trim", 1.5, "qqq", "same")
        hold = run(D, Q, S, y, TR, s, e, 0.33, "hold", 1.5, "qqq", "same")
        vals = []
        for j in range(1, len(base["trades"]) + 1):
            r = run(D, Q, S, y, TR, s, e, 0.33, "trim", 1.5, "qqq", "same", skip=(j,))
            vals.append((j, base["trades"][j - 1][0], round(r["end"], 3), round(r["maxdd"], 4)))
        loo[f"{sd}|{kind}"] = {"base_end": round(base["end"], 3), "hold_end": round(hold["end"], 3), "skip_one": vals}
    out["leave_one_trade_out"] = loo

    # rolling 10-year starts (first session of each year), sim, QQQ core, w33
    roll = []
    for yr in range(2000, 2017):
        s = idx(D, f"{yr}-01-01")
        ee = idx(D, f"{yr+10}-01-01") - 1
        row = {"start": D[s], "end": D[ee], "SPY": round(bh(S, D, s, ee)["end"], 3), "QQQ": round(bh(Q, D, s, ee)["end"], 3)}
        for rule, m in (("hold", 1.5), ("trim", 1.5), ("band", 1.5), ("annual", 1.5)):
            r = run(D, Q, S, y, SIM, s, ee, 0.33, rule, m, "qqq", "same")
            row[rule] = round(r["end"], 3); row[rule + "_dd"] = round(r["maxdd"], 4)
            row[rule + "_at"] = round(r["end_after_tax"], 3)
            rn = run(D, Q, S, y, SIM, s, ee, 0.33, rule, m, "qqq", "next") if rule != "hold" else r
            row[rule + "_next"] = round(rn["end"], 3)
        roll.append(row)
    out["rolling_10y_sim_w33"] = roll
    # frontier: every (w, rule) on each path, QQQ core, same close; which hold configs are dominated
    fr = {}
    for sd, kind in (("1999-03-10", "sim"), ("2000-01-03", "sim"), ("2010-02-11", "real"), ("2010-02-11", "sim")):
        s = idx(D, sd)
        TR = SIM if kind == "sim" else REAL
        pts = []
        for w in (0.05, 0.10, 0.15, 0.20, 0.25, 0.33, 0.40, 0.50):
            for rule, m in (("hold", 1.5), ("trim", 1.25), ("trim", 1.5), ("trim", 2.0), ("band", 1.5), ("annual", 1.5)):
                r = run(D, Q, S, y, TR, s, e, w, rule, m, "qqq", "same")
                pts.append({"w": w, "rule": rule + ("" if rule in ("hold", "annual") else str(m)), "end": round(r["end"], 3),
                            "end_at": round(r["end_after_tax"], 3), "maxdd": round(r["maxdd"], 4), "n": len(r["trades"])})
        for p in pts:
            p["dominated_by"] = [f"{q['rule']}@w{int(q['w']*100)}" for q in pts if q is not p and q["end"] >= p["end"] and q["maxdd"] >= p["maxdd"] and (q["end"] > p["end"] or q["maxdd"] > p["maxdd"])][:6]
        fr[f"{sd}|{kind}"] = {"SPY": fmt(bh(S, D, s, e)), "QQQ": fmt(bh(Q, D, s, e)), "points": pts}
    out["frontier"] = fr
    json.dump(out, open(os.path.join(HERE, "results.json"), "w"), indent=1)
    return out


if __name__ == "__main__":
    o = main()
    print(json.dumps(o["model_check"], indent=0))
