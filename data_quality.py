"""
data_quality.py
───────────────
S3 (approved 2026-12-25): daily check that today's logged row matches real
market data, so bad values stop feeding signals and backtests unnoticed.

Checks today's SPY row in gex_log.csv against flow_history.csv (Yahoo closes,
updated earlier in the same run by flow_extras.py):
  - spot_price vs the close: flags a gap over 1% (the 2pm snapshot can differ
    by up to ~1%; the 6pm run should be close). Seen: placeholders such as
    624.00 on 2026-04-01 vs a real 655.24.
  - spy_rsi_14 vs RSI-14 recomputed from the closes with the logger's own
    formula (simple average): flags a gap over 5 points, i.e. a bad input.
It never edits the logs. Findings go to data_quality.json and, if a private
chat is set (TELEGRAM_PRIVATE_CHAT_ID), a private Telegram note. Always exits 0.
"""
import csv
import json
import os
from datetime import datetime, timezone

OUT = "data_quality.json"
SPOT_GAP, RSI_GAP = 0.01, 5.0


def num(x):
    try:
        return float(x)
    except (TypeError, ValueError):
        return None


def simple_rsi(closes, n=14):
    """Same formula as the logger and deep_history_backtest.calc_rsi (simple
    average of the last 14 changes), so thresholds like RSI < 30 match."""
    if len(closes) < n + 1:
        return None
    ch = [closes[k] - closes[k - 1] for k in range(len(closes) - n, len(closes))]
    g = sum(max(c, 0) for c in ch) / n
    l = sum(max(-c, 0) for c in ch) / n
    return 100.0 if l == 0 else 100 - 100 / (1 + g / l)


def check(date=None):
    gex = [r for r in csv.DictReader(open("gex_log.csv")) if r.get("ticker", "SPY").strip() == "SPY"]
    if not gex:
        return {"date": None, "findings": ["gex_log.csv is empty"]}
    row = next((r for r in gex if r["date"] == date), None) if date else gex[-1]
    if row is None:
        return {"date": date, "findings": [f"no gex_log row for {date}"]}
    d = row["date"]
    hist = [(r["date"], num(r["spy"])) for r in csv.DictReader(open("flow_history.csv")) if num(r.get("spy"))]
    idx = next((k for k, (x, _) in enumerate(hist) if x == d), None)
    findings = []
    if idx is None:
        findings.append(f"{d}: no market close in flow_history (holiday, or close not in yet)")
    else:
        close = hist[idx][1]
        spot = num(row.get("spot_price"))
        if spot and abs(spot / close - 1) > SPOT_GAP:
            findings.append(f"{d}: logged SPY {spot:.2f} vs close {close:.2f} ({(spot / close - 1) * 100:+.1f}%)")
        rsi_log = num(row.get("spy_rsi_14"))
        rsi_calc = simple_rsi([c for _, c in hist[max(0, idx - 120): idx + 1]])
        if rsi_log is not None and rsi_calc is not None and abs(rsi_log - rsi_calc) > RSI_GAP:
            findings.append(f"{d}: logged RSI {rsi_log:.1f} vs {rsi_calc:.1f} from closes")
    return {"date": d, "checked_at": datetime.now(timezone.utc).isoformat(timespec="seconds"), "findings": findings}


def main():
    try:
        res = check()
    except Exception as e:  # never fail the run
        res = {"date": None, "findings": [f"data check could not run: {e}"]}
    with open(OUT, "w") as fh:
        json.dump(res, fh, indent=1)
    if not res["findings"]:
        print(f"  Data quality {res['date']}: ok")
        return
    for f in res["findings"]:
        print(f"  Data quality: {f}")
    chat, token = os.environ.get("TELEGRAM_PRIVATE_CHAT_ID", ""), os.environ.get("TELEGRAM_TOKEN", "") or os.environ.get("TELEGRAM_BOT_TOKEN", "")
    if chat and token:
        try:
            import requests
            requests.post(f"https://api.telegram.org/bot{token}/sendMessage",
                          json={"chat_id": chat, "text": "Data check:\n" + "\n".join(res["findings"])}, timeout=15)
        except Exception as e:
            print(f"  (private alert failed: {e})")


if __name__ == "__main__":
    main()
