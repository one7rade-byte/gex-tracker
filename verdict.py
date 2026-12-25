"""Today's call: one verdict for the top of the dashboard and Telegram.

It combines the inputs that used to give separate answers:
  - the -8% buy plan (quick_action ladder),
  - the regime signal and the dip-only buy filter (buy_filter.py),
  - fear and credit stress, money flow and the yield curve (quick_action),
  - the oil, rate-hike and de-risk chain (macro_chain.json).

Long / cash only: the calls are BUY TODAY, WAIT FOR A DIP LOW, HOLD,
HOLD: NO NEW SIZE and DE-RISK. De-risk means no new adds, smaller size and
tighter stops; trimming is the trader's call. Never "sell" or "short".

STRONG BUY shows only on a day a buy zone actually triggers: the dip filter
fires, or a buy-plan level is hit that day. Every other buy-zone day reads
WAIT FOR A DIP LOW.

Writes verdict.json (new file). Reads only; it changes no existing data file.
Rules-based read, not financial advice.
"""
import json
import os

OUT = "verdict.json"
MACRO = "macro_chain.json"

TONE_RANK = {"green": 0, "blue": 1, "gray": 1, "amber": 2, "red": 3}


def _load(path):
    try:
        with open(path, encoding="utf-8") as fh:
            return json.load(fh)
    except (OSError, ValueError):
        return None


def _d(iso):
    """2026-11-19 -> Nov 19."""
    try:
        import datetime as _dt
        return _dt.date.fromisoformat(iso).strftime("%b %-d")
    except (TypeError, ValueError):
        return iso or ""


def decide(date, signal, lad, bf, stress, stress_why, confirmed, n_conf, n_total,
           curve=None, mf=None, macro=None):
    """Return the verdict dict. bf is buy_filter.today_status(date) or None."""
    signal = (signal or "").upper()
    macro = macro if macro is not None else (_load(MACRO) or {})
    if macro.get("date") and macro["date"] != date:
        macro = {}
    oil = (macro.get("oil") or {}).get("level") or "NO DATA"
    rate = (macro.get("rate") or {}).get("level") or "NO DATA"
    derisk = [d for d in (macro.get("derisk") or []) if d.get("flag") == "DE-RISK"]
    plateau = [d for d in (macro.get("derisk") or []) if d.get("flag") == "PLATEAU WATCH"]
    caution = bool(curve and curve.get("caution"))
    mf_state = (mf or {}).get("state") or ""

    tiers = (lad or {}).get("tiers") or []
    hit_today = [t for t in tiers if t.get("hit_date") == date]
    zone_open = bool(lad and lad.get("tranches_hit"))
    deep = bool(lad and lad.get("mode") == "DEEP")
    fired = bool(bf and bf.get("fired"))
    setup = bool(bf and bf.get("candidate") and not fired) or (
        bf is None and signal in ("STRONG_BUY", "BUY_WATCH"))
    held_back = (bf or {}).get("held_back") or ""

    oil_rate_hot = oil == "ALERT" or rate in ("RATE SHOCK", "RATE WATCH")
    oil_rate_warm = oil == "WATCH" or rate == "RATE PRESSURE"
    regime_bad = signal in ("DEFENSIVE", "CRISIS", "EXIT")
    half = bool(stress) or caution or oil_rate_hot or oil_rate_warm or mf_state == "RISK-OFF FLOWS"

    # Next level that would turn this into a buy, for the wait / hold lines.
    nxt = ""
    if zone_open and not deep and len(tiers) > 1 and tiers[1].get("price"):
        nxt = f"or if SPY closes below {tiers[1]['price']:.2f} (deep-drop switch, Buy 2)"
    elif zone_open and deep and len(tiers) > 2 and not tiers[2].get("hit_date") and tiers[2].get("price"):
        nxt = f"or if SPY reaches {tiers[2]['price']:.2f} (Buy 3)"
    elif not zone_open and tiers and tiers[0].get("price"):
        nxt = f"or if SPY closes below {tiers[0]['price']:.2f} (-8% buy zone)"

    if fired or hit_today:
        strong = True
        why = []
        if fired:
            why.append("the dip filter fired at a dip low")
        for t in hit_today:
            why.append(f"{t['label'].split(' (')[0]} hit at {t['price']:.2f}")
        call = "BUY TODAY: HALF SIZE" if half else "BUY TODAY"
        tone = "green"
        line = "Strong buy: " + " and ".join(why) + "."
        if half:
            line += " Use half size: " + ", ".join(w for w, on in (
                ("fear is still high", bool(stress)),
                ("money flow is risk-off", mf_state == "RISK-OFF FLOWS"),
                ("yield-curve caution is on", caution),
                (f"oil {oil.lower()}", oil in ("ALERT", "WATCH")),
                (f"rates {rate.lower()}", rate in ("RATE SHOCK", "RATE WATCH", "RATE PRESSURE"))) if on) + "."
    elif signal == "OVERSOLD_PANIC" and not (zone_open and deep):
        # S1: fear at an extreme is never a de-risk call (never exit into a drop)
        strong = False
        call, tone = "HOLD: FOLLOW THE DIP PLAN", "amber"
        line = ("Fear at an extreme (RSI under 30, VIX 30+). Not a time to de-risk. "
                "Follow the dip plan in small steps; more downside is possible"
                + (f"; the next buy comes at a dip alert, {nxt}" if nxt else "") + ".")
    elif (regime_bad or oil_rate_hot or (stress and not zone_open)) and not (zone_open and deep):
        strong = False
        call, tone = "DE-RISK: NO NEW BUYS", "red" if (regime_bad or rate == "RATE SHOCK") else "amber"
        why = [w for w, on in ((stress_why, stress and stress_why),
                               (f"regime {signal.lower()}", regime_bad),
                               (f"oil {oil.lower()}", oil == "ALERT"),
                               (f"rates {rate.lower()}", rate in ("RATE SHOCK", "RATE WATCH"))) if on]
        line = ("No new adds, smaller size, tighter stops: " + ", ".join(why) + ". "
                "Not a sell signal; trimming is your call.")
        if derisk:
            line += " De-risk names: " + ", ".join(d["ticker"] for d in derisk) + "."
    elif zone_open or setup:
        strong = False
        call, tone = "HOLD: WAIT FOR A DIP LOW", "amber"
        parts = []
        done = [t for t in tiers if t.get("hit_date")]
        if done:
            parts.append(", ".join(f"{t['label'].split(' (')[0]} came on {_d(t['hit_date'])} at {t['price']:.2f}" for t in done))
        if setup:
            parts.append("a buy setup is building but SPY isn't at a dip low" + (f" ({held_back})" if held_back else ""))
        if stress:
            parts.append(f"fear is still high ({stress_why}), so a retest is likely")
        line = ("; ".join(parts) + ". " if parts else "") + "Next buy only at a dip alert" + (f", {nxt}" if nxt else "") + "."
        line = line[0].upper() + line[1:]
    elif signal == "CAUTION" or oil_rate_warm or derisk:
        strong = False
        call, tone = "HOLD: NO NEW SIZE", "amber"
        why = [w for w, on in (("regime weakening", signal == "CAUTION"),
                               (f"oil {oil.lower()}", oil == "WATCH"),
                               (f"rates {rate.lower()}", rate == "RATE PRESSURE"),
                               ("de-risk names flagged: " + ", ".join(d["ticker"] for d in derisk), bool(derisk))) if on]
        line = "Hold, no new size: " + ", ".join(why) + ". Not a sell signal."
    else:
        strong = False
        call, tone = "HOLD", "blue"
        line = "No buy trigger and no stress. Hold" + (f"; the next buy comes at a dip alert, {nxt}" if nxt else "") + "."

    # The inputs, each in one line, so the reasons sit under the call.
    reasons = []
    if lad:
        t1 = tiers[0] if tiers else {}
        reasons.append({"label": "Buy plan", "tone": "green" if hit_today else "amber" if zone_open else "gray",
                        "text": (f"SPY {lad['drawdown_pct']:+.1f}% from its {_d(lad['ath_date'])} high. "
                                 + (f"{'Deep drop, 3 buys' if deep else 'Normal correction, 1 buy'}; "
                                    f"{lad['tranches_hit']} of {3 if deep else 1} done" if zone_open else
                                    f"Buy zone opens at {t1.get('price', 0):.2f}"))})
    reasons.append({"label": "Dip filter", "tone": "green" if fired else "amber" if setup else "gray",
                    "text": ("Fired today at a dip low" if fired else
                             "Setup only, no alert" + (f": {held_back}" if held_back else "") if setup else
                             "No buy setup today")})
    reasons.append({"label": "Regime", "tone": "red" if regime_bad else "amber" if signal in ("CAUTION", "OVERSOLD_PANIC") else "gray",
                    "text": (signal.replace("_", " ").title() or "n/a")
                    + (" (shown as Setup: not at a dip low)" if signal in ("STRONG_BUY", "BUY_WATCH") and not fired else "")})
    reasons.append({"label": "Fear and credit", "tone": "red" if stress else "gray",
                    "text": (f"Stress: {stress_why}" if stress else "No stress") + f"; {n_conf} of {n_total} confirmations to add more"
                    + (" (enough)" if confirmed else "")})
    if mf:
        reasons.append({"label": "Money flow", "tone": "amber" if mf_state == "RISK-OFF FLOWS" else "green" if mf_state == "RISK-ON FLOWS" else "gray",
                        "text": f"{mf_state.title() or 'n/a'}, risk appetite {round(mf.get('percentile') or 0)}th percentile"
                        + ("; be patient on adds" if mf_state == "RISK-OFF FLOWS" else "")})
    reasons.append({"label": "Oil and rates", "tone": "red" if oil_rate_hot else "amber" if oil_rate_warm else "gray",
                    "text": f"Oil {oil.lower()}, rates {rate.lower()}"
                    + (f"; plateau watch: {', '.join(d['ticker'] for d in plateau[:4])}" if plateau else "")})
    if curve:
        reasons.append({"label": "Yield curve", "tone": "amber" if caution else "gray",
                        "text": f"{str(curve.get('regime', '')).title()}" + ("; caution on, half size" if caution else "; caution off")})

    return {"date": date, "call": call, "tone": tone, "strong_buy": strong, "line": line,
            "reasons": reasons,
            "inputs": {"regime_signal": signal, "dip_fired": fired, "dip_setup": setup, "plan_hit_today": bool(hit_today),
                       "plan_zone_open": zone_open, "plan_mode": (lad or {}).get("mode"), "stress": bool(stress),
                       "oil": oil, "rate": rate, "money_flow": mf_state, "curve_caution": caution},
            "note": "Rules-based read, not financial advice. Long or cash only."}


def write(v):
    with open(OUT, "w", encoding="utf-8") as fh:
        json.dump(v, fh, indent=1)


def telegram_lines(v):
    icon = {"green": "🟢", "amber": "🟡", "red": "🔴", "blue": "🔵"}.get(v.get("tone"), "⚪")
    return [f"{icon} TODAY'S CALL: {v['call']}", v["line"]]
