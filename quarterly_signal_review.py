"""
quarterly_signal_review.py
──────────────────────────
Hindsight review of the dashboard's daily buy calls. Run once a quarter.

It grades every logged trading day (regime_log.csv regime_signal; SPY
closes from flow_history.csv) against what SPY actually did next, and lists:
  - right buys   : buy call on a day that turned out to be a buy opportunity
  - early buys   : buy call followed by a further drop of 5%+ within 20 days
  - missed buys  : a buy opportunity the system did NOT call a buy
  - wrong de-risk: CAUTION / DEFENSIVE / CRISIS called within 3% of a low
                   that then rallied 3%+ (the "exit into a drop" error)

Definitions (fixed, so quarters are comparable):
  buy opportunity : a dip (SPY 3%+ below its 252-day high, from
                    flow_history.csv), the close is within 2% of the lowest
                    close from 10 days before to 20 days after, AND SPY is
                    3%+ higher 20 trading days later. Breakouts near the
                    high are not counted: the plan buys dips.
  buy call        : regime_signal STRONG_BUY or BUY_WATCH. Graded at any
                    depth: "right" if it closed within 2% of the window low
                    and SPY was 3%+ higher 20 days later, "early" if a 5%+
                    drop followed. Only missed buys require the 3% dip.
  live / backfill : rows before LIVE_FROM were backfilled; counts are
                    reported separately and by episode (same verdict within
                    10 trading days = one episode).

It never edits the logged signals. The verdicts go to signal_review.csv
(one row per graded day, rewritten each run) and signal_review_summary.json,
so the original calls stay auditable and the hindsight mark sits next to
them. Days without 20 trading days of future yet are marked "pending".

Usage:  python quarterly_signal_review.py            # all history
        python quarterly_signal_review.py 2026-10-01 # print one quarter's list
"""
import csv
import json
import statistics as st
import sys
from collections import Counter, defaultdict

BUY = {"STRONG_BUY", "BUY_WATCH", "OVERSOLD_PANIC"}  # OVERSOLD_PANIC (S1) is a buy-small call
# regime_log rows before this date were backfilled, not called live (live logging
# started 2026-08-18). buy_alerts.json was first built on 2026-12-13, so every
# dip alert before then is a backfill of today's frozen filter, not a live call.
LIVE_FROM, ALERTS_LIVE_FROM = "2026-08-18", "2026-12-13"
DERISK = {"CAUTION", "DEFENSIVE", "CRISIS"}
H, PRE, NEAR, PAYOFF, EARLY_DROP, DIP = 20, 10, 0.02, 0.03, -0.05, -0.03


def num(x):
    try:
        return float(x)
    except (TypeError, ValueError):
        return None


def quarter(d):
    return f"{d[:4]}-Q{(int(d[5:7]) - 1) // 3 + 1}"


def main():
    gex = {r["date"]: r for r in csv.DictReader(open("gex_log.csv"))}
    # 252-day high from the long price history (gex_log only starts 2026-03-30)
    fh = [(r["date"], num(r["spy"])) for r in csv.DictReader(open("flow_history.csv")) if num(r.get("spy"))]
    dd252 = {d: c / max(x for _, x in fh[max(0, k - 251): k + 1]) - 1 for k, (d, c) in enumerate(fh)}
    reg = {r["date"]: r for r in csv.DictReader(open("regime_log.csv"))}
    # Grade on flow_history.csv closes: gex_log spot_price has backfilled
    # placeholder values on some early days (e.g. 624.00 on 2026-04-01 vs a
    # real close of 655.24).
    close = dict(fh)
    # Only real trading days: market-holiday rows in the logs (e.g. 2026-06-19,
    # 07-03, 09-07, 11-26) repeat the prior day and would shift the windows.
    days = sorted(d for d in gex if d in reg and close.get(d))
    px = [close[d] for d in days]
    bad_spot = [d for d in days if close.get(d) and num(gex[d]["spot_price"]) and abs(num(gex[d]["spot_price"]) / close[d] - 1) > 0.005]
    n = len(days)
    rows = []
    for i, d in enumerate(days):
        sig = reg[d]["regime_signal"]
        row = {
            "date": d, "quarter": quarter(d), "signal": sig, "live": d >= LIVE_FROM,
            "gex_label": gex[d].get("signal", ""),
            "spy": px[i], "from_high_pct": round(dd252[d] * 100, 1) if d in dd252 else None,
            "rsi": num(gex[d].get("spy_rsi_14")), "vix": num(gex[d].get("vix")),
            "net_gex_b": num(gex[d].get("net_gex_b")),
            "composite": num(reg[d].get("composite_score")),
        }
        if i + H >= n:
            row.update(verdict="pending", fwd20_pct=None, drop_after_pct=None, opportunity="")
            rows.append(row)
            continue
        fwd = px[i + H] / px[i] - 1
        lo = min(px[max(0, i - PRE): i + H + 1])
        drop = min(px[i: i + H + 1]) / px[i] - 1
        dip = row["from_high_pct"] is not None and row["from_high_pct"] <= DIP * 100
        at_low = px[i] / lo - 1 <= NEAR and fwd >= PAYOFF
        opp = dip and at_low
        if sig in BUY:
            # graded the same way at any depth, so shallow calls can score right as well as early
            v = "right buy" if at_low else "early buy" if drop <= EARLY_DROP else "buy, ok"
        elif sig in DERISK:
            v = "wrong de-risk" if (px[i] / lo - 1 <= 0.03 and fwd >= PAYOFF) else "de-risk, ok"
        else:
            v = "missed buy" if opp else "hold, ok"
        # opportunity also counts de-risk days at a low (within 3%, then +3%)
        opp_any = opp or v == "wrong de-risk"
        row.update(verdict=v, fwd20_pct=round(fwd * 100, 1), drop_after_pct=round(drop * 100, 1), opportunity=opp_any)
        rows.append(row)

    # Grade the dip-buy alerts (buy_filter.py -> buy_alerts.json) the same way
    alerts = []
    try:
        ba = json.load(open("buy_alerts.json"))
        idx = {d: i for i, d in enumerate(days)}
        for a in ba.get("alerts", []):
            i = idx.get(a["date"])
            if i is None:
                continue
            if i + H >= n:
                alerts.append({"date": a["date"], "kind": a.get("kind"), "verdict": "pending"}); continue
            fwd = px[i + H] / px[i] - 1
            lo = min(px[max(0, i - PRE): i + H + 1])
            drop = min(px[i: i + H + 1]) / px[i] - 1
            v = "right buy" if (px[i] / lo - 1 <= NEAR and fwd >= PAYOFF) else "early buy" if drop <= EARLY_DROP else "buy, ok"
            alerts.append({"date": a["date"], "kind": a.get("kind"), "verdict": v, "live": a["date"] >= ALERTS_LIVE_FROM,
                           "fwd20_pct": round(fwd * 100, 1), "drop_after_pct": round(drop * 100, 1)})
    except FileNotFoundError:
        pass
    by_day_alert = {a["date"]: a["verdict"] for a in alerts}
    for r in rows:
        r["dip_alert"] = by_day_alert.get(r["date"], "")

    with open("signal_review.csv", "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)

    def episodes(dates):
        k, last, pos = 0, None, {d: j for j, d in enumerate(days)}
        for d in dates:
            if last is None or pos[d] - pos[last] > 10:
                k += 1
            last = d
        return k

    def tally(sub):
        out = {}
        for v in ("right buy", "early buy", "missed buy", "wrong de-risk", "buy, ok", "hold, ok", "de-risk, ok"):
            ds = [r["date"] for r in sub if r["verdict"] == v]
            if ds:
                out[v] = {"days": len(ds), "episodes": episodes(ds)}
        return out

    by_q = defaultdict(Counter)
    for r in rows:
        by_q[r["quarter"]][r["verdict"]] += 1

    def feat(v):
        g = [r for r in rows if r["verdict"] == v]
        out = {"n": len(g)}
        for k in ("from_high_pct", "rsi", "vix", "net_gex_b", "composite", "fwd20_pct"):
            vals = [r[k] for r in g if r[k] is not None]
            out[k + "_median"] = round(st.median(vals), 1) if vals else None
        out["signals"] = dict(Counter(r["signal"] for r in g))
        return out

    graded = [r for r in rows if r["verdict"] != "pending"]
    opps = [r for r in graded if r["opportunity"]]
    calls = [r for r in graded if r["signal"] in BUY]
    summary = {
        "definitions": {"buy_opportunity": f"SPY {DIP:.0%} or more below its 252-day high, close within {NEAR:.0%} of the lowest close from {PRE} days before to {H} days after, and SPY +{PAYOFF:.0%} or more {H} days later",
                        "buy_call": sorted(BUY), "early_buy": f"buy call followed by a {EARLY_DROP:.0%} or worse drop within {H} days"},
        "graded_days": len(graded), "pending_days": n - len(graded),
        "first_day": days[0], "last_day": days[-1],
        "opportunities": len(opps),
        "opportunity_days": [r["date"] for r in opps],
        "opportunities_caught_by_regime_label_pct": round(100 * sum(r["signal"] in BUY for r in opps) / len(opps)) if opps else None,
        "opportunities_caught_by_dip_alert_pct": round(100 * sum(bool(r["dip_alert"]) for r in opps) / len(opps)) if opps else None,
        "buy_calls": len(calls),
        "buy_call_precision_pct": round(100 * sum(r["verdict"] == "right buy" for r in calls) / len(calls)) if calls else None,
        "by_quarter": {q: dict(c) for q, c in sorted(by_q.items())},
        "live_from": LIVE_FROM,
        "live": tally([r for r in graded if r["live"]]),
        "backfilled": tally([r for r in graded if not r["live"]]),
        "profiles": {v: feat(v) for v in ("right buy", "missed buy", "early buy", "wrong de-risk", "buy, ok", "hold, ok")},
        "gex_log_spot_mismatch_days": bad_spot,
        "dip_alerts": alerts,
        # Shown in the dashboard's Full History table as a "Looking back" tag
        "marks": {r["date"]: {"verdict": r["verdict"], "signal": r["signal"], "live": r["live"], "fwd20_pct": r["fwd20_pct"], "drop_after_pct": r["drop_after_pct"]}
                  for r in graded if r["verdict"] in ("right buy", "early buy", "missed buy", "wrong de-risk")},
        "dip_alerts_count": dict(Counter(a["verdict"] for a in alerts)),
        "caveat": "Hindsight labels on a short live history; one market path. Count episodes, not days: neighbouring days are one decision. Grades use the after-close label and close; the 2pm label/price shown live can differ (11 label changes seen Oct-Dec 2026). Use to find patterns worth testing, not as proof.",
    }
    with open("signal_review_summary.json", "w") as fh:
        json.dump(summary, fh, indent=1)

    want = sys.argv[1] if len(sys.argv) > 1 else None
    print(json.dumps({k: summary[k] for k in ("live", "backfilled", "graded_days", "pending_days", "opportunities", "opportunity_days", "opportunities_caught_by_regime_label_pct", "opportunities_caught_by_dip_alert_pct", "buy_calls", "buy_call_precision_pct", "dip_alerts_count")}, indent=1))
    for v in ("missed buy", "early buy", "wrong de-risk", "right buy"):
        lst = [r for r in graded if r["verdict"] == v and (not want or r["date"] >= want)]
        print(f"\n{v} ({len(lst)}):")
        for r in lst:
            print(f"  {r['date']} {r['signal']:<11} SPY {r['spy']:.2f} high {r['from_high_pct']:+.1f}% RSI {r['rsi']} VIX {r['vix']} GEX {r['net_gex_b']} comp {r['composite']} -> 20d {r['fwd20_pct']:+.1f}% drop {r['drop_after_pct']:+.1f}%")
    print("\ndip alerts:", json.dumps(alerts, indent=0))


if __name__ == "__main__":
    main()
