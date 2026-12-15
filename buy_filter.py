"""
buy_filter.py - dip-only gate for the Telegram buy alert, plus a self-check.

Reads regime_log.csv, flow_history.csv and gex_log.csv (never changes them)
and writes one new file, buy_alerts.json. The logged regime_signal is left
exactly as regime_analyzer.py wrote it; only the alert wording changes.

Rule (tuned on Mar 30 - Dec 11 2026, so treat as on probation):
  A buy alert goes out only when
    1. the regime says STRONG_BUY or BUY_WATCH, or it is a panic day
       (VIX >= 30 or VIX9D/VIX >= 1.10, RSI < 35, HYG >= 74, GEX < 0), and
    2. SPY is at least 3% below its 20-day high, and
    3. SPY is at its lowest close of the last 10 trading days, and
    4. within the same selloff, SPY is at least 3% below the last alert.
       A selloff ends once SPY is back within 1% of its 20-day high.
Self-check: 5 trading days after each alert, record the return and whether
SPY closed 2% or more below the alert price in between. A 5-day gain under
1%, or that lower low, marks the alert REVIEW (a bigger dip came after it).

Switch off: set BUY_DIP_FILTER=off (env or repo variable), or ENABLED=False.
"""
import csv, json, os

HERE = os.path.dirname(os.path.abspath(__file__))
ENABLED = os.environ.get("BUY_DIP_FILTER", "on").lower() not in ("off", "0", "false")
OUT = os.path.join(HERE, "buy_alerts.json")
RULES = {"frozen_on": "2026-12-13", "depth": 0.03, "newlow_days": 10, "high_days": 20,
         "rearm": 0.03, "reset_within": 0.01, "panic_vix": 30.0, "panic_r9": 1.10,
         "panic_rsi": 35.0, "panic_hyg_min": 74.0, "check_days": 5, "lower_low": 0.02, "min_ret": 0.01}
BUY = ("STRONG_BUY", "BUY_WATCH")
LABEL = {"STRONG_BUY": "STRONG BUY — deep neg GEX + oversold + macro healthy",
         "BUY_WATCH": "BUY WATCH — setup building, scale in",
         "STRONG_HOLD": "GREEN Strong hold — max positive regime",
         "HOLD": "HOLD — no setup (composite below the entry gate)",
         "CAUTION": "AMBER Caution — overbought pullback, tighten stops",
         "DEFENSIVE": "RED Defensive — credit stress, reduce exposure",
         "CRISIS": "RED CRISIS — credit crisis, exit longs"}


def _f(v):
    try:
        return float(v)
    except (TypeError, ValueError):
        return None


def _rows(name):
    p = os.path.join(HERE, name)
    if not os.path.exists(p):
        return []
    with open(p, newline="", encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


def load():
    px = {}
    for r in _rows("flow_history.csv"):
        v = _f(r.get("spy"))
        if v:
            px[r["date"][:10]] = v
    gex = {r["date"][:10]: r for r in _rows("gex_log.csv") if r.get("ticker", "SPY") == "SPY"}
    reg = {r["date"][:10]: r for r in _rows("regime_log.csv")}
    last_flow = max(px) if px else ""
    for d, r in gex.items():          # today's close may not be in flow_history yet
        if d > last_flow and _f(r.get("spot_price")):
            px[d] = _f(r["spot_price"])
    return px, gex, reg


def evaluate(px, reg):
    dates = sorted(px)
    idx = {d: i for i, d in enumerate(dates)}
    alerts, days, last = [], [], None
    for d in sorted(x for x in reg if x in idx):
        i, c, r = idx[d], px[d], reg[d]
        hi = max(px[x] for x in dates[max(0, i - RULES["high_days"] + 1):i + 1])
        lo = min(px[x] for x in dates[max(0, i - RULES["newlow_days"] + 1):i + 1])
        dd = c / hi - 1
        if dd > -RULES["reset_within"]:
            last = None
        sig = r.get("regime_signal", "")
        vix, r9, rsi = _f(r.get("vix")), _f(r.get("vix9d_ratio")), _f(r.get("spy_rsi"))
        hyg, g = _f(r.get("hyg")), _f(r.get("gex_b"))
        panic = (vix is not None and rsi is not None and g is not None and
                 (vix >= RULES["panic_vix"] or (r9 or 0) >= RULES["panic_r9"]) and
                 rsi < RULES["panic_rsi"] and (hyg or 0) >= RULES["panic_hyg_min"] and g < 0)
        base = sig in BUY
        reason = None
        if base or panic:
            if dd > -RULES["depth"]:
                reason = f"SPY only {abs(dd)*100:.1f}% below its 20-day high (needs 3%)"
            elif c > lo + 1e-9:
                reason = "SPY is not at a 10-day closing low"
            elif last and c > last * (1 - RULES["rearm"]):
                reason = f"not 3% below the last alert in this selloff ({last:.2f})"
        fire = (base or panic) and reason is None
        if fire:
            last = c
            j = i + RULES["check_days"]
            chk = {"status": "pending"}
            if j < len(dates):
                ret = px[dates[j]] / c - 1
                low = min(px[x] for x in dates[i + 1:j + 1])
                ll = low <= c * (1 - RULES["lower_low"])
                flag = "lower low after" if ll else ("weak 5-day gain" if ret < RULES["min_ret"] else None)
                chk = {"status": "review" if flag else "ok", "flag": flag,
                       "ret_5d": round(ret, 4), "lowest_next_5d": round(low, 2),
                       "lower_low": ll, "checked_on": dates[j]}
            alerts.append({"date": d, "spy": round(c, 2), "kind": "panic" if (panic and not base) else "regime",
                           "regime_signal": sig, "below_20d_high": round(dd, 4), **chk})
        days.append({"date": d, "regime_signal": sig, "candidate": base or panic,
                     "fired": fire, "held_back": reason})
    return alerts, days


def main():
    px, gex, reg = load()
    alerts, days = evaluate(px, reg)
    labels = {}
    for d, r in gex.items():
        rs = reg.get(d, {}).get("regime_signal")
        if rs and LABEL.get(rs) and LABEL[rs] != r.get("signal"):
            labels[d] = {"logged": r.get("signal", ""), "current_rule": LABEL[rs]}
    today = days[-1] if days else {}
    cand = {x["date"]: {"fired": x["fired"], "held_back": x["held_back"]} for x in days if x["candidate"]}
    out = {"enabled": ENABLED, "rules": RULES, "today": today, "alerts": alerts, "candidates": cand,
           "label_fixes": labels,
           "summary": {"alerts": len(alerts),
                       "ok": sum(a["status"] == "ok" for a in alerts),
                       "review": sum(a["status"] == "review" for a in alerts),
                       "pending": sum(a["status"] == "pending" for a in alerts),
                       "raw_buy_days": sum(1 for x in days if x["regime_signal"] in BUY)}}
    with open(OUT, "w", encoding="utf-8") as fh:
        json.dump(out, fh, indent=1)
    print(f"Buy filter ({'on' if ENABLED else 'off'}): today {today.get('date')} "
          f"{'FIRED' if today.get('fired') else 'no alert'}; {len(alerts)} alerts in history, "
          f"{out['summary']['review']} flagged for review; {len(labels)} label fixes")
    return out


def today_status(date):
    """For quick_action: {'fired', 'held_back', 'candidate'} for date, or None
    when the filter is off or buy_alerts.json is for another day."""
    if not ENABLED or not os.path.exists(OUT):
        return None
    with open(OUT, encoding="utf-8") as fh:
        t = json.load(fh).get("today", {})
    return t if t.get("date") == date else None


def headline_override(signal, date=None):
    """For telegram_notify: (headline, action) or None to keep the default.
    Only used when buy_alerts.json is for the same date as the GEX row."""
    if not ENABLED or not os.path.exists(OUT):
        return None
    with open(OUT, encoding="utf-8") as fh:
        t = json.load(fh).get("today", {})
    if date and t.get("date") != date:
        return None
    if t.get("fired"):
        return ("🟢 DIP BUY ALERT — SPY at a filtered dip low",
                "📌 Action: Consider adding to long-term positions today. "
                "Filter: 3%+ under the 20-day high, at a 10-day low, 3%+ under the last alert.")
    if signal in BUY:
        return ("🟡 BUY SETUP — not at a dip low yet",
                f"📌 Action: Wait. Alert held back: {t.get('held_back') or 'filter not met'}.")
    return None


def telegram_lines():
    """Self-check lines for alerts whose 5-day check finished today."""
    if not os.path.exists(OUT):
        return ""
    with open(OUT, encoding="utf-8") as fh:
        d = json.load(fh)
    today = d.get("today", {}).get("date")
    lines = []
    for a in d.get("alerts", []):
        if a.get("checked_on") == today:
            tag = "✅ held up" if a["status"] == "ok" else f"⚠️ flagged: {a.get('flag')}"
            lines.append(f"Buy alert check {a['date']}: SPY {a['ret_5d']*100:+.1f}% in 5 days"
                         f"{', lower low followed' if a['lower_low'] else ''} — {tag}")
    return "\n".join(lines)


if __name__ == "__main__":
    main()
