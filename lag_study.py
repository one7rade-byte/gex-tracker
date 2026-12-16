"""
lag_study.py -- "how long do I have to react?" for each link in the chain.

Measures, from history, the typical window and range for:
  1. Crude up  -> retail gasoline up        (weeks)    WTI vs EIA weekly retail gas
  1b Crude down-> retail gasoline down      (weeks)    the slow side ("rockets and feathers")
  2. Gasoline  -> CPI energy print          (months)   gas vs CPI gasoline index
  3. Market    -> FOMC hike                 (days)     3-month bill pricing in a hike vs the decision
  4. FOMC hike -> prime rate                (days)     Fed target upper bound vs prime
  5. FOMC hike -> savings / 12-month CD     (months)   FDIC national averages (monthly, since 2009)
  6. Oil ALERT -> 2Y +25bp / next hike      (days)     from macro_chain tier signals (if log exists)

Writes lag_study_summary.json. Each result: median, 25th-75th range, min-max, n,
and the episodes used, so every number can be checked.

Runs in GitHub Actions (workflow_dispatch). Data:
  - Yahoo CL=F (WTI) daily, chunked fetch (no monthly-bar downsampling)
  - FRED: GASREGW (retail gas, weekly), CUSR0000SETB01 (CPI gasoline), DFEDTARU /
    DFEDTAR (Fed target), DPRIME (prime), SNDR (savings), NDR12MCD (12-month CD)
    fredgraph.csv first; if it times out, the FRED API with secret FRED_API_KEY
  - Treasury 3-month bill (home.treasury.gov)
National savings/CD averages are dominated by big banks that barely move;
online-bank rates have no free history, so that result understates how fast
high-yield accounts reprice. The output says so.
Not financial advice.
"""
from __future__ import annotations

import csv
import datetime as dt
import json
import os
import statistics as st
import sys
import urllib.parse

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import macro_chain as mc  # noqa: E402

OUT = os.path.join(HERE, "lag_study_summary.json")


# ------------------------------------------------------------------ data
def fred(series_id, start="1990-01-01"):
    s = mc.fred_series(series_id)
    key = os.environ.get("FRED_API_KEY")
    if not s and key:
        url = ("https://api.stlouisfed.org/fred/series/observations?"
               + urllib.parse.urlencode({"series_id": series_id, "api_key": key,
                                         "file_type": "json", "observation_start": start}))
        try:
            data = json.loads(mc._get(url))
            for o in data.get("observations", []):
                try:
                    s[dt.date.fromisoformat(o["date"])] = float(o["value"])
                except ValueError:
                    pass
        except Exception as e:
            print(f"  warn: FRED API {series_id}: {e}", file=sys.stderr)
    return s


def weekly(daily, anchor=None):
    """Average of daily values per week ending on the anchor weekday (Monday,
    the day EIA's retail survey is taken)."""
    buckets = {}
    for d, v in daily.items():
        wk = d - dt.timedelta(days=d.weekday())  # Monday of that week
        buckets.setdefault(wk, []).append(v)
    return {k: sum(v) / len(v) for k, v in buckets.items()}


def to_monday(series):
    return {d - dt.timedelta(days=d.weekday()): v for d, v in series.items()}


def summarize(vals, unit, episodes):
    vals = [v for v in vals if v is not None]
    if not vals:
        return {"n": 0, "unit": unit, "note": "no usable episodes (data missing?)", "episodes": episodes}
    q = sorted(vals)

    def pct(p):
        k = (len(q) - 1) * p
        lo, hi = int(k), min(int(k) + 1, len(q) - 1)
        return round(q[lo] + (q[hi] - q[lo]) * (k - lo), 1)
    return {"n": len(q), "unit": unit, "median": round(st.median(q), 1),
            "typical_range": [pct(0.25), pct(0.75)], "min_max": [q[0], q[-1]],
            "small_sample": len(q) < 8, "episodes": episodes}


# ------------------------------------------------------------ 1. crude -> gas
def crude_to_gas(wti_w, gas_w, move=0.15, span=4, horizon=12, rising=True):
    """Event study. An event is a 4-week crude move of >= +15% (or <= -15%).
    Lag = weeks until retail gas has made half of its 12-week response, and
    weeks until 80%. 13-week cooldown so one episode counts once."""
    weeks = sorted(set(wti_w) & set(gas_w))
    lag50, lag80, eps = [], [], []
    last = None
    for i in range(span, len(weeks) - horizon):
        w0, w = weeks[i - span], weeks[i]
        ch = wti_w[w] / wti_w[w0] - 1
        hit = ch >= move if rising else ch <= -move
        if not hit or (last is not None and i - last < 13):
            continue
        last = i
        base = gas_w[weeks[i - span]]
        path = [gas_w[weeks[i - span + k]] / base - 1 for k in range(0, span + horizon + 1)]
        final = max(path) if rising else min(path)
        if (rising and final <= 0.01) or (not rising and final >= -0.01):
            eps.append({"crude_week": w.isoformat(), "crude_move": round(ch, 3),
                        "gas_move": round(final, 3), "note": "gas barely moved"})
            continue

        def first(frac):
            for k, p in enumerate(path):
                if (rising and p >= frac * final) or (not rising and p <= frac * final):
                    return max(0, k - span)  # weeks after crude crossed the 15% line
            return None
            return None
        a, b = first(0.5), first(0.8)
        lag50.append(a)
        lag80.append(b)
        eps.append({"crude_week": w.isoformat(), "crude_move": round(ch, 3),
                    "gas_move": round(final, 3), "weeks_to_half": a, "weeks_to_80pct": b})
    return {"half_of_move": summarize(lag50, "weeks after crude has moved 15% in 4 weeks", eps),
            "80pct_of_move": summarize(lag80, "weeks after crude has moved 15% in 4 weeks", [])}


# ------------------------------------------------------------ 2. gas -> CPI
def gas_to_cpi(gas_w, cpi_gas_m, max_lag=3):
    """Correlation of monthly % changes in retail gas (month average) with the
    CPI gasoline index at lags 0..3 months. CPI for month M is published
    about 2 weeks into month M+1, so lag 0 already means 'next month's print'."""
    mon = {}
    for d, v in gas_w.items():
        mon.setdefault(dt.date(d.year, d.month, 1), []).append(v)
    gm = {k: sum(v) / len(v) for k, v in mon.items()}
    cm = {dt.date(d.year, d.month, 1): v for d, v in cpi_gas_m.items()}
    months = sorted(set(gm) & set(cm))
    gchg = {months[i]: gm[months[i]] / gm[months[i - 1]] - 1 for i in range(1, len(months))}
    cchg = {months[i]: cm[months[i]] / cm[months[i - 1]] - 1 for i in range(1, len(months))}
    keys = sorted(gchg)
    out = {}
    for L in range(0, max_lag + 1):
        xs, ys = [], []
        for i, k in enumerate(keys):
            if i + L < len(keys) and keys[i + L] in cchg:
                xs.append(gchg[k])
                ys.append(cchg[keys[i + L]])
        out[f"lag_{L}_months"] = round(_corr(xs, ys), 3) if len(xs) > 24 else None
    best = max((v, k) for k, v in out.items() if v is not None) if any(out.values()) else (None, None)
    return {"correlation_by_lag": out, "best_lag": best[1],
            "reading": "lag_0 = the CPI month matching the gas month, released ~2 weeks after it ends"}


def _corr(x, y):
    if len(x) < 3:
        return float("nan")
    mx, my = sum(x) / len(x), sum(y) / len(y)
    sxy = sum((a - mx) * (b - my) for a, b in zip(x, y))
    sx = sum((a - mx) ** 2 for a in x) ** 0.5
    sy = sum((b - my) ** 2 for b in y) ** 0.5
    return sxy / (sx * sy) if sx and sy else float("nan")


# ------------------------------------------------------------ 3-5. Fed chain
def fed_changes(target):
    """[(date, old, new)] for each change in the Fed target series."""
    ds = sorted(target)
    out = []
    for a, b in zip(ds, ds[1:]):
        if abs(target[b] - target[a]) >= 0.1:
            out.append((b, target[a], target[b]))
    return out


def market_lead(changes, bill3m, hikes_only=True):
    """Days before each hike that the 3-month bill had priced at least half of it
    (bill - old target >= 50% of the move) and kept it priced until the decision."""
    lead, eps = [], []
    bd = sorted(bill3m)
    for d, old, new in changes:
        size = new - old
        if hikes_only and size <= 0:
            continue
        window = [x for x in bd if d - dt.timedelta(days=150) <= x < d]
        if len(window) < 40:
            continue
        need = old + 0.5 * size
        first = None
        for x in reversed(window):  # walk back while it stays priced
            if bill3m[x] >= need:
                first = x
            else:
                break
        days = (d - first).days if first else 0
        lead.append(days)
        eps.append({"decision": d.isoformat(), "move_bp": round(size * 100),
                    "priced_from": first.isoformat() if first else None, "lead_days": days})
    return summarize(lead, "calendar days the market priced the hike before it happened", eps)


def follow_lag(changes, follower, max_days, step_days=1, hikes_only=True, min_move=0.05):
    """Days (or months) until the follower series has moved up by >= min_move
    after each hike."""
    fd = sorted(follower)
    lags, eps = [], []
    for d, old, new in changes:
        if hikes_only and new <= old:
            continue
        before = [x for x in fd if x < d]
        if not before:
            continue
        base = follower[before[-1]]
        lag = None
        for x in fd:
            if x < d:
                continue
            if (x - d).days > max_days:
                break
            if follower[x] - base >= min_move:
                lag = (x - d).days // step_days
                break
        lags.append(lag)
        eps.append({"decision": d.isoformat(), "follower_before": base, "lag": lag})
    got = [x for x in lags if x is not None]
    res = summarize(got, "days" if step_days == 1 else "months", eps)
    res["never_moved_within_window"] = sum(1 for x in lags if x is None)
    return res


# ------------------------------------------------------------ 6. alert lead
def alert_lead(log_path, y2, changes):
    """From macro_chain_backtest's daily tier history: days from the first oil
    ALERT of a cluster to (a) the 2Y yield being +25bp and (b) the next hike."""
    if not os.path.exists(log_path):
        return {"note": "run macro_chain_backtest.py first"}
    with open(log_path) as f:
        rows = list(csv.DictReader(f))
    starts, prev = [], None
    for r in rows:
        d = dt.date.fromisoformat(r["date"])
        if r["oil_level"] == "ALERT" and (prev is None or (d - prev).days > 30):
            starts.append(d)
        if r["oil_level"] == "ALERT":
            prev = d
    ys = sorted(y2)
    to_y2, to_hike, eps = [], [], []
    for s in starts:
        base = next((y2[x] for x in reversed(ys) if x <= s), None)
        a = next(((x - s).days for x in ys if s < x <= s + dt.timedelta(days=180)
                  and base is not None and y2[x] - base >= 0.25), None)
        b = next(((d - s).days for d, o, n in changes if n > o and s < d <= s + dt.timedelta(days=365)), None)
        to_y2.append(a)
        to_hike.append(b)
        eps.append({"alert": s.isoformat(), "days_to_2y_plus25bp": a, "days_to_next_hike": b})
    return {"to_2y_plus_25bp": summarize([x for x in to_y2 if x is not None], "days", eps),
            "to_next_hike": summarize([x for x in to_hike if x is not None], "days", []),
            "alerts_with_no_2y_move_in_180d": sum(1 for x in to_y2 if x is None),
            "alerts_with_no_hike_in_365d": sum(1 for x in to_hike if x is None)}


def run(S=None):
    if S is None:
        wti = mc.yahoo_daily("CL=F", dt.date(1990, 1, 1))
        S = {"wti": wti, "gas": fred("GASREGW"), "cpi_gas": fred("CUSR0000SETB01"),
             "target": {**fred("DFEDTAR"), **fred("DFEDTARU")},  # old single target + upper bound since 2008
             "prime": fred("DPRIME"), "savings": fred("SNDR"), "cd12": fred("NDR12MCD")}
        nom = mc.treasury_curve("nominal", 1990)
        S["bill3m"] = {d: v.get("3 mo") for d, v in nom.items() if v.get("3 mo") is not None}
        S["y2"] = {d: v["2 yr"] for d, v in nom.items() if "2 yr" in v}
    wti_w = weekly({d: v for d, v in S["wti"].items() if v > 5})  # drop the 2020 negative print
    gas_w = to_monday(S["gas"])
    ch = fed_changes(S["target"]) if S.get("target") else []
    res = {
        "generated_at": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
        "crude_up_to_gas": crude_to_gas(wti_w, gas_w, rising=True) if gas_w else {"note": "no gas data"},
        "crude_down_to_gas": crude_to_gas(wti_w, gas_w, rising=False) if gas_w else {"note": "no gas data"},
        "gas_to_cpi": gas_to_cpi(gas_w, S["cpi_gas"]) if gas_w and S.get("cpi_gas") else {"note": "no CPI data"},
        "market_prices_hike_ahead": market_lead(ch, S.get("bill3m", {})) if ch else {"note": "no Fed data"},
        "hike_to_prime": follow_lag(ch, S.get("prime", {}), max_days=10) if ch else {"note": "no Fed data"},
        "hike_to_savings_avg": follow_lag(ch, S.get("savings", {}), max_days=400, step_days=30,
                                          min_move=0.02) if ch else {"note": "no Fed data"},
        "hike_to_12m_cd_avg": follow_lag(ch, S.get("cd12", {}), max_days=400, step_days=30,
                                         min_move=0.05) if ch else {"note": "no Fed data"},
        "oil_alert_lead": alert_lead(os.path.join(HERE, "macro_chain_backtest_daily.csv"),
                                     S.get("y2", {}), ch),
        "caveats": [
            "Savings and CD numbers are FDIC national averages, monthly, since 2009; they are "
            "dominated by big banks and understate how fast online high-yield accounts reprice.",
            "Hike episodes: about 17 (2004-06), 9 (2015-18), 11 (2022-23). Small n; read ranges, not points.",
            "Crude-to-gas uses EIA's Monday retail survey; weekly granularity, so +/-1 week.",
        ],
    }
    with open(OUT, "w") as f:
        json.dump(res, f, indent=2, default=str)
    return res


if __name__ == "__main__":
    r = run()
    for k in ("crude_up_to_gas", "crude_down_to_gas"):
        print(k, json.dumps(r[k].get("half_of_move", r[k]), default=str)[:300])
    for k in ("market_prices_hike_ahead", "hike_to_prime", "hike_to_savings_avg", "hike_to_12m_cd_avg"):
        v = r[k]
        print(k, v.get("median"), v.get("typical_range"), "n=", v.get("n"))
