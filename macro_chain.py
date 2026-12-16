"""
macro_chain.py -- one7rade "where is money moving" chain for the GEX tracker.

Three linked tiers plus one combined positioning view:

  Tier 1  OIL SHOCK      5 oil-stress gauges; ALERT when 3+ turn at once.
  Tier 2  RATE-HIKE RISK the oil shock pushed through to rates
                         (2Y yield jump, Fed tightening shape, fed funds futures).
  Tier 3  DE-RISK LIST   tracked names showing plateau signs; flagged
                         DE-RISK only while tier 2 is active.
  View    POSITIONING    one answer: money is moving out of X into Y,
                         what the chain says, and the stance under your rules.

Stdlib only (no pandas). Runs inside GitHub Actions like the other daily
scripts, because Yahoo / Treasury are not reachable from Claude's sandbox.

Usage (daily, after the GEX pull):
    python macro_chain.py             # refresh oil_rates_history.csv, write macro_chain.json,
                                      # append macro_chain_log.csv (all in the repo root)
    python macro_chain.py --backfill  # one-time: rebuild oil_rates_history.csv from 2004
    python macro_chain.py --offline   # no network, read the repo files only

RULES ARE FROZEN AS OF 2026-12-12. Do not retune thresholds from the forward
log; judge them on future data only (same discipline as research/derisk/).
Under the "does it show where money is moving, backed by history" rule, every
tier is labeled INFORMATION ONLY until macro_chain_backtest.py and the forward
log back it up.

Long/cash account convention: no output ever says "sell" or "short". DE-RISK
means: no new adds, smaller size, tighten stops. Trimming is the owner's call.
Not financial advice.
"""
from __future__ import annotations

import csv
import datetime as dt
import json
import math
import os
import sys
import time
import urllib.parse
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
CACHE_DIR = os.path.join(HERE, "data_cache")
OUT_JSON = os.path.join(HERE, "macro_chain.json")
OUT_LOG = os.path.join(HERE, "macro_chain_log.csv")


# Optional inputs that already exist in the gex-tracker repo. Paths are
# relative to the repo root. If a file is missing the view says so and
# carries on; nothing here is required.
SECTOR_ROTATION_JSON = os.environ.get("MC_SECTOR_ROTATION", "sector_rotation_top.json")
MARKET_SCAN_JSON = os.environ.get("MC_MARKET_SCAN", "market_scan_top.json")
# Set these two to the real file names in the repo (I could not read it).
MONEY_FLOW_JSON = os.environ.get("MC_MONEY_FLOW", "money_flow.json")
GEX_LEVELS_JSON = os.environ.get("MC_GEX_LEVELS", "macro_chain_gex_input.json")

UA = {"User-Agent": "Mozilla/5.0 (gex-tracker macro_chain)"}

# ---------------------------------------------------------------- frozen rules
RULES = {
    "frozen_on": "2026-12-12",
    "lookback_days": 10,          # change window for every "turn"
    "pct_window": 756,            # trailing ~3y distribution for percentiles
    "pct_min_obs": 252,           # need >= 1y of history to rank
    "pct_trigger": 90,            # a gauge "turns" at its 90th percentile move...
    # ...AND the move clears an absolute floor, so a calm year's tiny
    # 90th-percentile wiggle cannot fire it
    "floors": {
        "ovx": 5.0,               # OVX points in 10 days
        "curve": 0.02,            # USO/USL ratio +2% (front month outrunning 12-month strip)
        "rbob": 0.08,             # gasoline futures +8%
        "xle_qqq": 0.04,          # energy beating Nasdaq by 4%
        "breakeven": 0.10,        # 5Y breakeven +10bp
    },
    "oil_alert_count": 3,
    "oil_watch_count": 2,
    "rate": {
        "y2_jump_bp": 15,         # 2Y +15bp in 10 days, and >= 90th pct
        "flattener_window": 20,   # 2Y rising faster than 10Y over 20 days
        "ff_jump_bp": 10,         # fed funds futures implied rate +10bp in 10 days
    },
    "plateau_trigger": 3,         # plateau signs needed to list a name
}

OIL_GAUGES = ["ovx", "curve", "rbob", "xle_qqq", "breakeven"]
GAUGE_LABEL = {
    "ovx": "Oil volatility (OVX) jumping",
    "curve": "Crude curve tightening (front month beating the 12-month strip)",
    "rbob": "Gasoline futures surging",
    "xle_qqq": "Money rotating from tech into energy",
    "breakeven": "5-year inflation expectations rising",
}

# Yahoo symbols. USO (front-month heavy) vs USL (12-month strip) is the free
# daily proxy for the crude futures curve: when nearby supply gets tight the
# front month outruns the strip and USO/USL rises.
YAHOO = {
    "ovx": "^OVX", "cl": "CL=F", "rb": "RB=F", "uso": "USO", "usl": "USL",
    "xle": "XLE", "qqq": "QQQ", "spy": "SPY", "tlt": "TLT", "ief": "IEF",
    "hyg": "HYG", "gld": "GLD", "uup": "UUP", "zq": "ZQ=F",
}
TRACKED = ["SPY", "QQQ", "AAPL", "MSFT", "NVDA", "GOOGL", "AMZN", "META", "TSLA"]
LONG_DURATION = {"QQQ", "AAPL", "MSFT", "NVDA", "GOOGL", "AMZN", "META", "TSLA"}


# ================================================================== data fetch
def _get(url, tries=3):
    last = None
    for i in range(tries):
        try:
            req = urllib.request.Request(url, headers=UA)
            with urllib.request.urlopen(req, timeout=30) as r:
                return r.read().decode("utf-8", "replace")
        except Exception as e:  # network hiccups are normal on Actions
            last = e
            time.sleep(2 * (i + 1))
    raise RuntimeError(f"fetch failed: {url} ({last})")


def yahoo_daily(symbol, start, end=None):
    """Daily closes {date: close}. Fetched in 3-year chunks with period1/period2,
    because Yahoo silently downsamples long ranges to monthly bars (the same bug
    found and fixed in deep_history_backtest.py)."""
    end = end or dt.date.today() + dt.timedelta(days=1)
    out = {}
    cur = start
    while cur < end:
        nxt = min(end, cur + dt.timedelta(days=365 * 3))
        p1 = int(dt.datetime(cur.year, cur.month, cur.day, tzinfo=dt.timezone.utc).timestamp())
        p2 = int(dt.datetime(nxt.year, nxt.month, nxt.day, tzinfo=dt.timezone.utc).timestamp())
        url = (f"https://query1.finance.yahoo.com/v8/finance/chart/{urllib.parse.quote(symbol)}"
               f"?period1={p1}&period2={p2}&interval=1d&events=history")
        try:
            data = json.loads(_get(url))
            res = (data.get("chart", {}).get("result") or [None])[0]
        except Exception as e:
            print(f"  warn: {symbol} {cur}: {e}", file=sys.stderr)
            res = None
        if res and res.get("timestamp"):
            off = (res.get("meta") or {}).get("gmtoffset", 0) or 0
            closes = res["indicators"]["quote"][0].get("close") or []
            for ts, c in zip(res["timestamp"], closes):
                if c is None or (isinstance(c, float) and math.isnan(c)):
                    continue
                d = dt.datetime.fromtimestamp(ts + off, dt.timezone.utc).date()
                out[d] = float(c)
        cur = nxt
    return out


def treasury_curve(kind, start_year, end_year=None):
    """{date: {tenor: yield%}} from home.treasury.gov (the same source the
    yield-curve line already uses). kind: 'nominal' or 'real'."""
    end_year = end_year or dt.date.today().year
    typ = "daily_treasury_yield_curve" if kind == "nominal" else "daily_treasury_real_yield_curve"
    out = {}
    for y in range(start_year, end_year + 1):
        url = ("https://home.treasury.gov/resource-center/data-chart-center/interest-rates/"
               f"daily-treasury-rates.csv/{y}/all?type={typ}&field_tdr_date_value={y}&page&_format=csv")
        try:
            text = _get(url)
        except Exception as e:
            print(f"  warn: treasury {kind} {y}: {e}", file=sys.stderr)
            continue
        rows = list(csv.reader(text.splitlines()))
        if not rows:
            continue
        head = [h.strip().lower() for h in rows[0]]
        for r in rows[1:]:
            if not r or not r[0].strip():
                continue
            try:
                d = dt.datetime.strptime(r[0].strip(), "%m/%d/%Y").date()
            except ValueError:
                continue
            rec = {}
            for h, v in zip(head, r):
                if h in ("2 yr", "5 yr", "10 yr"):
                    try:
                        rec[h] = float(v)
                    except ValueError:
                        pass
            if rec:
                out[d] = rec
    return out


def fred_series(series_id):
    """Fallback only (FRED timed out from GitHub's servers before)."""
    out = {}
    try:
        text = _get(f"https://fred.stlouisfed.org/graph/fredgraph.csv?id={series_id}")
    except Exception as e:
        print(f"  warn: FRED {series_id}: {e}", file=sys.stderr)
        return out
    for r in list(csv.reader(text.splitlines()))[1:]:
        try:
            out[dt.date.fromisoformat(r[0])] = float(r[1])
        except (ValueError, IndexError):
            pass
    return out


def _cache_path(name):
    return os.path.join(CACHE_DIR, f"{name}.csv")


def save_series(name, s):
    os.makedirs(CACHE_DIR, exist_ok=True)
    with open(_cache_path(name), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["date", "value"])
        for d in sorted(s):
            w.writerow([d.isoformat(), s[d]])


def load_series(name):
    p = _cache_path(name)
    if not os.path.exists(p):
        return {}
    with open(p) as f:
        return {dt.date.fromisoformat(r["date"]): float(r["value"]) for r in csv.DictReader(f)}


# --------------------------------------------------- the repo's own data store
# Everything lives in the gex-tracker repo root as CSV/JSON committed by
# gex_daily.yml, read by index.html from raw.githubusercontent.com.
#   flow_history.csv  (daily since 1999): spy qqq tlt ief hyg gld uup ...  -> reused
#   yield_curve.csv   (daily since 1990): y2 y10                           -> reused
#   oil_rates_history.csv (NEW, same wide date-first schema): the series the
#       repo does not have yet: ovx cl rb uso usl xle zq be5 + tracked closes
FLOW_HISTORY = "flow_history.csv"
YIELD_CURVE = "yield_curve.csv"
OIL_HISTORY = os.environ.get("MC_OIL_HISTORY", "oil_rates_history.csv")
NEW_COLS = ["ovx", "cl", "rb", "uso", "usl", "xle", "zq", "be5"] + \
    [t.lower() for t in TRACKED if t not in ("SPY", "QQQ")]  # SPY/QQQ already in flow_history.csv
REUSE_FLOW = {"spy": "spy", "qqq": "qqq", "tlt": "tlt", "ief": "ief", "hyg": "hyg",
              "gld": "gld", "uup": "uup"}


def _repo_path(name):
    for p in (name, os.path.join(HERE, name)):
        if os.path.exists(p):
            return p
    return name


def read_wide(path, cols=None):
    """{col: {date: float}} from a date-first wide CSV like flow_history.csv."""
    out = {}
    p = _repo_path(path)
    if not os.path.exists(p):
        return out
    with open(p, newline="") as f:
        for r in csv.DictReader(f):
            try:
                d = dt.date.fromisoformat(r["date"])
            except (KeyError, ValueError):
                continue
            for k, v in r.items():
                if k == "date" or (cols and k not in cols) or v in ("", None):
                    continue
                try:
                    out.setdefault(k, {})[d] = float(v)
                except ValueError:
                    pass
    return out


def write_wide(path, data, cols):
    dates = sorted({d for c in cols for d in data.get(c, {})})
    with open(_repo_path(path) if os.path.exists(_repo_path(path)) else path, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["date"] + cols)
        for d in dates:
            w.writerow([d.isoformat()] + [("" if data.get(c, {}).get(d) is None
                                            else round(data[c][d], 6)) for c in cols])


def update_oil_history(start):
    """Fetch the NEW series from `start` and merge into oil_rates_history.csv
    (new values win for overlapping dates, so late revisions land)."""
    hist = read_wide(OIL_HISTORY)
    fresh = {k: yahoo_daily(YAHOO[k], start) for k in ("ovx", "cl", "rb", "uso", "usl", "xle", "zq")}
    for t in TRACKED:
        if t not in ("SPY", "QQQ"):
            fresh[t.lower()] = yahoo_daily(t, start)
    nom = treasury_curve("nominal", start.year)
    real = treasury_curve("real", max(start.year, 2003))
    be = {d: nom[d]["5 yr"] - real[d]["5 yr"]
          for d in nom if d in real and "5 yr" in nom[d] and "5 yr" in real[d]}
    if not be:
        print("  info: Treasury breakeven unavailable, trying FRED T5YIE", file=sys.stderr)
        be = {d: v for d, v in fred_series("T5YIE").items() if d >= start}
    fresh["be5"] = be
    for k, v in fresh.items():
        hist.setdefault(k, {}).update(v)
    write_wide(OIL_HISTORY, hist, NEW_COLS)
    return hist


def fetch_all(start=None, extra_tickers=(), offline=False, backfill=False):
    """Load every input from the repo's store. Daily run: refresh the last ~3
    weeks of the new series first. Backfill: rebuild them from `start`."""
    if not offline:
        since = start if backfill else dt.date.today() - dt.timedelta(days=21)
        update_oil_history(since)
    S = {}
    flow = read_wide(FLOW_HISTORY, set(REUSE_FLOW.values()))
    for k, col in REUSE_FLOW.items():
        S[k] = flow.get(col, {})
    yc = read_wide(YIELD_CURVE, {"y2", "y10"})
    S["y2"], S["y10"] = yc.get("y2", {}), yc.get("y10", {})
    oil = read_wide(OIL_HISTORY)
    for k in NEW_COLS:
        S[k] = oil.get(k, {})
    if not offline:
        for t in extra_tickers:  # scanner names: live only, not stored
            S[t.lower()] = yahoo_daily(t, dt.date.today() - dt.timedelta(days=420))
    return S


# ================================================================ calculations
def align(series, calendar, max_gap=3):
    """Values on the trading calendar, forward-filling up to max_gap days
    (Treasury holidays, futures sessions). Older gaps stay None."""
    out, last, age = [], None, 99
    keys = sorted(series)
    j = 0
    for d in calendar:
        while j < len(keys) and keys[j] <= d:
            last = series[keys[j]]
            age = 0 if keys[j] == d else (d - keys[j]).days
            j += 1
        if last is not None and keys and j and (d - keys[j - 1]).days <= max_gap + 2:
            out.append(last)
        else:
            out.append(None)
    return out


def change(xs, i, n, pct=False):
    if i - n < 0 or xs[i] is None or xs[i - n] is None:
        return None
    if pct:
        return None if xs[i - n] == 0 else xs[i] / xs[i - n] - 1
    return xs[i] - xs[i - n]


def ratio(a, b):
    return [None if (x is None or y in (None, 0)) else x / y for x, y in zip(a, b)]


def trailing_pct(vals, i, window, min_obs):
    """Percentile (0-100) of vals[i] against vals[i-window .. i-1] only.
    Strictly past data, so no look-ahead."""
    cur = vals[i]
    if cur is None:
        return None
    past = [v for v in vals[max(0, i - window):i] if v is not None]
    if len(past) < min_obs:
        return None
    below = sum(1 for v in past if v < cur)
    return 100.0 * below / len(past)


def rsi(closes, n=14):
    out = [None] * len(closes)
    gains = losses = 0.0
    prev = None
    k = 0
    ag = al = None
    for i, c in enumerate(closes):
        if c is None or prev is None:
            prev = c if c is not None else prev
            continue
        d = c - prev
        prev = c
        g, l = max(d, 0), max(-d, 0)
        k += 1
        if k <= n:
            gains += g
            losses += l
            if k == n:
                ag, al = gains / n, losses / n
        else:
            ag = (ag * (n - 1) + g) / n
            al = (al * (n - 1) + l) / n
        if ag is not None:
            out[i] = 100.0 if al == 0 else 100 - 100 / (1 + ag / al)
    return out


def sma(xs, i, n):
    w = xs[max(0, i - n + 1):i + 1]
    if len(w) < n or any(v is None for v in w):
        return None
    return sum(w) / n


# ------------------------------------------------------------- tier 1: oil
def oil_metrics(S):
    """Per-day 10-day moves for the 5 oil gauges, on the QQQ trading calendar."""
    cal = sorted(S["qqq"])
    A = {k: align(S[k], cal) for k in ("ovx", "rb", "uso", "usl", "xle", "qqq", "be5")}
    L = RULES["lookback_days"]
    curve = ratio(A["uso"], A["usl"])
    xq = ratio(A["xle"], A["qqq"])
    m = {"ovx": [], "curve": [], "rbob": [], "xle_qqq": [], "breakeven": []}
    for i in range(len(cal)):
        m["ovx"].append(change(A["ovx"], i, L))
        m["curve"].append(change(curve, i, L, pct=True))
        m["rbob"].append(change(A["rb"], i, L, pct=True))
        m["xle_qqq"].append(change(xq, i, L, pct=True))
        m["breakeven"].append(change(A["be5"], i, L))
    return cal, m, A


def oil_tier(cal, m, i):
    R = RULES
    gauges, count, avail = {}, 0, 0
    for g in OIL_GAUGES:
        v = m[g][i]
        p = trailing_pct(m[g], i, R["pct_window"], R["pct_min_obs"])
        on = None
        if v is not None and p is not None:
            avail += 1
            on = bool(p >= R["pct_trigger"] and v >= R["floors"][g])
            count += int(on)
        gauges[g] = {"label": GAUGE_LABEL[g], "move_10d": v, "percentile": p, "turning": on}
    if avail < 3:
        level = "NO DATA"  # run the one-time backfill first
    elif count >= R["oil_alert_count"]:
        level = "ALERT"
    elif count >= R["oil_watch_count"]:
        level = "WATCH"
    else:
        level = "CALM"
    return {"level": level, "count": count, "available": avail, "gauges": gauges}


# ------------------------------------------------------------- tier 2: rates
def rate_metrics(S, cal):
    y2 = align(S["y2"], cal)
    y10 = align(S["y10"], cal)
    zq = align(S["zq"], cal)
    implied = [None if v is None else 100 - v for v in zq]  # fed funds futures price -> rate
    L, F = RULES["lookback_days"], RULES["rate"]["flattener_window"]
    y2_chg = [change(y2, i, L) for i in range(len(cal))]
    return {"y2": y2, "y10": y10, "implied": implied, "y2_chg": y2_chg,
            "y2_chg20": [change(y2, i, F) for i in range(len(cal))],
            "y10_chg20": [change(y10, i, F) for i in range(len(cal))],
            "ff_chg": [change(implied, i, L) for i in range(len(cal))]}


def rate_tier(rm, i, oil_level):
    R = RULES
    rr = R["rate"]
    c = {}
    v = rm["y2_chg"][i]
    p = trailing_pct(rm["y2_chg"], i, R["pct_window"], R["pct_min_obs"])
    c["y2_jump"] = None if v is None or p is None else bool(v * 100 >= rr["y2_jump_bp"] and p >= R["pct_trigger"])
    a, b = rm["y2_chg20"][i], rm["y10_chg20"][i]
    c["bear_flattener"] = None if a is None or b is None else bool(a > 0 and a > b)
    f = rm["ff_chg"][i]
    # front ZQ contract rolls monthly; a roll can fake a jump, so this one only
    # counts if the 2Y agrees in direction
    c["fed_futures"] = None if f is None else bool(f * 100 >= rr["ff_jump_bp"] and (v or 0) > 0)
    n = sum(1 for x in c.values() if x)
    if oil_level == "ALERT" and n >= 2:
        level, why = "RATE SHOCK", "oil shock is passing through to Fed hike odds"
    elif oil_level in ("ALERT", "WATCH") and n >= 1:
        level, why = "RATE WATCH", "oil stress with early rate confirmation"
    elif n >= 2:
        level, why = "RATE PRESSURE", "rates tightening, not driven by oil"
    else:
        level, why = "CALM", "no rate confirmation"
    return {"level": level, "why": why, "confirmations": n, "checks": c,
            "y2": rm["y2"][i], "y10": rm["y10"][i],
            "y2_change_10d_bp": None if v is None else round(v * 100, 1),
            "fed_futures_implied": rm["implied"][i]}


RATE_ACTIVE = {"RATE SHOCK", "RATE WATCH", "RATE PRESSURE"}


# ------------------------------------------------------------- tier 3: plateau
def plateau_signs(closes, i, gex=None):
    """Plateau / rolling-over signs for one name at day i. gex is optional:
    {"gex": float, "call_wall": float} from the GEX pull."""
    c = closes[i]
    s = {}
    if c is None:
        return s
    roc = [change(closes, k, 20, pct=True) for k in range(max(0, i - 70), i + 1)]
    r_now = roc[-1]
    r_prev = roc[-11] if len(roc) > 10 else None
    r_max = max([x for x in roc[-60:] if x is not None], default=None)
    s["momentum_fading"] = None if None in (r_now, r_prev, r_max) else bool(
        r_now < r_prev and r_max > 0 and r_now <= 0.5 * r_max)
    rs = rsi(closes[max(0, i - 200):i + 1])
    win = closes[max(0, i - 59):i + 1]
    if len([x for x in win if x is not None]) >= 40 and rs[-1] is not None:
        hi = max(x for x in win if x is not None)
        hi_k = max(k for k, x in enumerate(win) if x == hi)
        rs_win = rs[-len(win):]
        rs_at_hi = rs_win[hi_k]
        s["rsi_divergence"] = bool(c >= 0.98 * hi and hi_k < len(win) - 3 and rs_at_hi is not None
                                   and rs[-1] <= rs_at_hi - 5) if rs_at_hi is not None else None
    else:
        s["rsi_divergence"] = None
    m50, m200 = sma(closes, i, 50), sma(closes, i, 200)
    s["below_50ma"] = None if m50 is None else bool(c < m50)
    s["below_200ma"] = None if m200 is None else bool(c < m200)
    g = (gex or {}).get("gex")
    w = (gex or {}).get("call_wall")
    s["negative_gamma"] = None if g is None else bool(g < 0)
    s["near_call_wall"] = None if not w else bool(0.99 * w <= c <= w * 1.002)
    return s


def derisk_tier(S, cal, i, rate_level, names, gex_inputs):
    out = []
    active = rate_level in RATE_ACTIVE
    for t in names:
        ser = S.get(t.lower())
        if not ser:
            continue
        closes = align(ser, cal)
        signs = plateau_signs(closes, i, gex_inputs.get(t))
        n = sum(1 for v in signs.values() if v)
        if n < RULES["plateau_trigger"]:
            continue
        flag = "DE-RISK" if active else "PLATEAU WATCH"
        out.append({
            "ticker": t, "flag": flag, "signs": n,
            "which": [k for k, v in signs.items() if v],
            "long_duration": t in LONG_DURATION,
            "action": ("No new adds, smaller size, tighten stops. Trimming is your call."
                       if flag == "DE-RISK" else "Plateau signs only. Keep the plan, no early adds."),
        })
    # long-duration tech first while rates are the threat
    out.sort(key=lambda r: (r["flag"] != "DE-RISK", not (active and r["long_duration"]), -r["signs"]))
    return out


# ------------------------------------------------------------- flows + view
FLOW_PAIRS = [  # (name, risky/rotating side, other side, label when ratio rises)
    ("energy_vs_tech", "xle", "qqq", ("energy", "tech")),
    ("stocks_vs_bonds", "spy", "tlt", ("stocks", "long Treasuries")),
    ("gold_vs_stocks", "gld", "spy", ("gold", "stocks")),
    ("junk_vs_treasuries", "hyg", "ief", ("junk bonds", "Treasuries")),
    ("dollar", "uup", None, ("the dollar", None)),
]


def flows(S, cal, i, n=20):
    rows = []
    for name, a, b, (up, down) in FLOW_PAIRS:
        A = align(S.get(a, {}), cal)
        B = align(S.get(b, {}), cal) if b else None
        r = ratio(A, B) if B else A
        v = change(r, i, n, pct=True)
        if v is None:
            continue
        if b:
            toward, away = (up, down) if v > 0 else (down, up)
        else:
            toward, away = (up, None) if v > 0 else (None, up)
        rows.append({"pair": name, "move_20d": round(v, 4), "toward": toward, "away_from": away})
    rows.sort(key=lambda r: -abs(r["move_20d"]))
    return rows


def _read_json(path):
    for p in (path, os.path.join(HERE, path)):
        if os.path.exists(p):
            try:
                with open(p) as f:
                    return json.load(f)
            except Exception:
                return None
    return None


def _pick(d, *keys):
    for k in keys:
        if isinstance(d, dict) and d.get(k) is not None:
            return d[k]
    return None


def positioning(oil, rate, derisk, flow_rows):
    """One answer: where money is moving, what the chain says, the stance."""
    rot = _read_json(SECTOR_ROTATION_JSON)
    mf = _read_json(MONEY_FLOW_JSON)
    leaders, laggers = [], []
    if isinstance(rot, dict):
        items = rot.get("ranked") or rot.get("tickers") or []
        for r in items if isinstance(items, list) else []:
            q = str(_pick(r, "quadrant", "status") or "").upper()
            t = _pick(r, "label", "ticker", "symbol")
            if q in ("LEADING", "IMPROVING"):
                leaders.append(t)
            elif q in ("WEAKENING", "LAGGING"):
                laggers.append(t)
    appetite = _pick(mf or {}, "percentile", "risk_appetite_percentile")
    mf_state = _pick(mf or {}, "state")
    mf_toward = [p.get("toward") for p in (mf or {}).get("pairs", []) if abs(p.get("z") or 0) >= 1.5]

    big = [r for r in flow_rows if abs(r["move_20d"]) >= 0.02][:3]
    into, out_of = [], []
    for r in big:
        if r["toward"] and r["toward"] not in into and r["toward"] not in out_of:
            into.append(r["toward"])
        if r["away_from"] and r["away_from"] not in out_of and r["away_from"] not in into:
            out_of.append(r["away_from"])
    if into or out_of:
        flow_line = f"Money is moving out of {', '.join(out_of) or 'nothing in particular'} " \
                    f"and into {', '.join(into) or 'cash-like assets'}."
    else:
        flow_line = "No big cross-asset moves in the last 20 days."
    if mf_state:
        flow_line += f" Money-flow card: {mf_state}" + (f", risk appetite {appetite:.0f}th pct" if appetite is not None else "") + "."
    if leaders:
        flow_line += f" Leading: {', '.join(map(str, leaders[:4]))}."

    d_names = [r["ticker"] for r in derisk if r["flag"] == "DE-RISK"]
    if rate["level"] == "RATE SHOCK":
        stance = ("DEFEND THE PLAN: oil is pushing Fed hike odds up. No new adds to "
                  "long-duration tech or TQQQ, half size elsewhere (same as Curve Caution).")
    elif rate["level"] in ("RATE WATCH", "RATE PRESSURE") or oil["level"] == "ALERT":
        stance = "BE STRICTER: keep the buy plan but smaller size and no early adds."
    elif oil["level"] == "WATCH":
        stance = "NORMAL, WATCH OIL: follow the plan; two oil gauges are turning."
    else:
        stance = "NORMAL: nothing in the oil-to-rates chain argues against the buy plan."
    if appetite is not None and appetite <= 20 and "NORMAL" in stance:
        stance += " Risk appetite is in its bottom 20%, so be patient on adds."

    chain = (f"Oil {oil['level']} ({oil['count']} of {oil['available']} gauges) -> "
             f"Rates {rate['level']} -> De-risk {len(d_names)} name(s)")
    return {
        "headline": f"{flow_line} {stance.split(':')[0].title()}.",
        "flow_line": flow_line, "chain_line": chain, "stance": stance,
        "derisk_names": d_names, "top_flows": flow_rows,
        "sector_leaders": leaders, "sector_laggers": laggers,
        "risk_appetite_percentile": appetite, "money_flow_state": mf_state,
        "money_flow_strong_pairs_toward": mf_toward,
        "inputs_missing": [p for p, v in ((SECTOR_ROTATION_JSON, rot), (MONEY_FLOW_JSON, mf)) if v is None],
        "status": "INFORMATION ONLY until the backtest and forward log back it up",
    }


def summary_lines(res):
    """Short lines for telegram_notify.py and the nightly email."""
    o, r, p = res["oil"], res["rate"], res["positioning"]
    turning = [o["gauges"][g]["label"] for g in OIL_GAUGES if o["gauges"][g]["turning"]]
    lines = [
        f"Oil shock: {o['level']} ({o['count']} of {o['available']})"
        + (f": {'; '.join(turning)}" if turning else ""),
        f"Rate-hike risk: {r['level']} ({r['why']}). 2Y {r['y2'] if r['y2'] is None else round(r['y2'], 2)}%, "
        f"{r['y2_change_10d_bp']}bp in 10 days",
        f"Money flow: {p['flow_line']}",
        f"Stance: {p['stance']}",
    ]
    if res["derisk"]:
        lines.append("Plateau list: " + ", ".join(f"{d['ticker']} ({d['flag']}, {d['signs']} signs)"
                                                  for d in res["derisk"][:6]))
    return lines


# ===================================================================== run
def scan_names():
    names = list(TRACKED)
    scan = _read_json(MARKET_SCAN_JSON)
    rows = scan if isinstance(scan, list) else (scan or {}).get("top") or (scan or {}).get("rows") or []
    for r in rows[:20]:
        t = _pick(r, "ticker", "symbol") if isinstance(r, dict) else None
        if t and t not in names:
            names.append(str(t))
    return names


def gex_inputs():
    """Latest gamma and call wall per name from the GEX pull's own logs:
    gex_log.csv (SPY net_gex_b, call_wall; QQQ qqq_gex_b) and mag7_log.csv."""
    out = {}
    for path, tcol, gcol, wcol in (("gex_log.csv", "ticker", "net_gex_b", "call_wall"),
                                   ("mag7_log.csv", "ticker", "gex_b", "call_wall")):
        p = _repo_path(path)
        if not os.path.exists(p):
            continue
        with open(p, newline="") as f:
            rows = list(csv.DictReader(f))
        if not rows:
            continue
        last = max(r.get("date", "") for r in rows)
        for r in rows:
            if r.get("date") != last:
                continue
            t = r.get(tcol)
            try:
                out[t] = {"gex": float(r[gcol]), "call_wall": float(r[wcol]) if r.get(wcol) else None}
            except (KeyError, ValueError, TypeError):
                pass
            if path == "gex_log.csv" and r.get("qqq_gex_b"):
                try:
                    out["QQQ"] = {"gex": float(r["qqq_gex_b"]), "call_wall": None}
                except ValueError:
                    pass
    return out


def evaluate(S, names, gex_in=None, day_index=None):
    cal, m, _ = oil_metrics(S)
    rm = rate_metrics(S, cal)
    i = len(cal) - 1 if day_index is None else day_index
    oil = oil_tier(cal, m, i)
    rate = rate_tier(rm, i, oil["level"])
    der = derisk_tier(S, cal, i, rate["level"], names, gex_in or {})
    fl = flows(S, cal, i)
    pos = positioning(oil, rate, der, fl)
    return {"date": cal[i].isoformat(), "rules": RULES, "oil": oil, "rate": rate,
            "derisk": der, "positioning": pos}


def append_log(res):
    new = not os.path.exists(OUT_LOG)
    with open(OUT_LOG, "a", newline="") as f:
        w = csv.writer(f)
        if new:
            w.writerow(["date", "oil_level", "oil_count", "rate_level", "rate_confirmations",
                        "y2", "derisk_names", "stance"])
        # one row per date (idempotent re-runs overwrite nothing, just skip)
        w.writerow([res["date"], res["oil"]["level"], res["oil"]["count"], res["rate"]["level"],
                    res["rate"]["confirmations"], res["rate"]["y2"],
                    "|".join(res["positioning"]["derisk_names"]),
                    res["positioning"]["stance"].split(":")[0]])


def already_logged(date):
    if not os.path.exists(OUT_LOG):
        return False
    with open(OUT_LOG) as f:
        return any(r.get("date") == date for r in csv.DictReader(f))


LAG_SUMMARY = "lag_study_summary.json"


def reaction_windows():
    """Typical reaction windows from lag_study_summary.json (if it has run)."""
    d = _read_json(LAG_SUMMARY) or {}

    def w(key, sub=None):
        v = d.get(key, {})
        v = v.get(sub, {}) if sub else v
        if not isinstance(v, dict) or not v.get("n"):
            return None
        return {"median": v.get("median"), "range": v.get("typical_range"), "unit": v.get("unit"), "n": v["n"]}
    return {"crude_up_to_gas": w("crude_up_to_gas", "half_of_move"),
            "crude_down_to_gas": w("crude_down_to_gas", "half_of_move"),
            "market_prices_hike_ahead": w("market_prices_hike_ahead"),
            "hike_to_prime": w("hike_to_prime"),
            "hike_to_savings_avg": w("hike_to_savings_avg"),
            "hike_to_12m_cd_avg": w("hike_to_12m_cd_avg"),
            "oil_alert_to_2y_plus_25bp": w("oil_alert_lead", "to_2y_plus_25bp"),
            "oil_alert_to_next_hike": w("oil_alert_lead", "to_next_hike")}


def telegram_lines():
    """For telegram_notify.py, same pattern as dip_quality.telegram_lines()."""
    d = _read_json(OUT_JSON)
    return "\n".join(d.get("summary_lines", [])) if d else ""


def main(argv):
    offline = "--offline" in argv
    backfill = "--backfill" in argv
    start = dt.date(2004, 1, 1) if backfill else None
    names = scan_names()
    extra = [n for n in names if n not in TRACKED]
    S = fetch_all(start, extra, offline=offline, backfill=backfill)
    if not S.get("qqq"):
        print("no QQQ data; nothing written", file=sys.stderr)
        return 1
    res = evaluate(S, names, gex_inputs())
    res["reaction_windows"] = reaction_windows()
    res["generated_at"] = dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")
    res["summary_lines"] = summary_lines(res)
    with open(OUT_JSON, "w") as f:
        json.dump(res, f, indent=2, default=str)
    if not already_logged(res["date"]):
        append_log(res)
    print("\n".join(res["summary_lines"]))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
