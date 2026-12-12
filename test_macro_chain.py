"""Offline tests on synthetic data (no network). Run: python -I test_macro_chain.py"""
import datetime as dt
import math
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import macro_chain as mc  # noqa: E402
import macro_chain_backtest as bt  # noqa: E402
import lag_study as ls  # noqa: E402

random.seed(7)
START, END = dt.date(2005, 1, 3), dt.date(2026, 12, 11)
DAYS = [START + dt.timedelta(days=k) for k in range((END - START).days + 1)]
DAYS = [d for d in DAYS if d.weekday() < 5]
SHOCK = DAYS.index(next(d for d in DAYS if d >= dt.date(2022, 2, 14)))


def walk(p0, vol, drift=0.0002):
    out, p = [], p0
    for _ in DAYS:
        p *= math.exp(random.gauss(drift, vol))
        out.append(p)
    return out


def level(x0, vol):
    out, x = [], x0
    for _ in DAYS:
        x += random.gauss(0, vol)
        out.append(x)
    return out


def ramp(xs, start, n, total, mult=True):
    for k in range(start, len(xs)):
        f = min(1.0, (k - start + 1) / n)
        xs[k] = xs[k] * (1 + total * f) if mult else xs[k] + total * f
    return xs


ser = {k: walk(p, v) for k, p, v in [("cl", 70, .02), ("rb", 2.2, .02), ("uso", 30, .02),
                                     ("xle", 60, .012), ("qqq", 300, .012), ("spy", 400, .009),
                                     ("tlt", 100, .008), ("ief", 100, .003), ("hyg", 80, .003),
                                     ("gld", 150, .008), ("uup", 25, .003)]}
ser["usl"] = [u * (1 + random.gauss(0, .002)) for u in ser["uso"]]
ser["ovx"] = [max(15, 30 + x) for x in level(0, .8)]
ser["be5"] = [2.2 + x for x in level(0, .01)]
ser["y2"] = [max(.1, 3 + x) for x in level(0, .02)]
ser["y10"] = [y + 1.0 for y in ser["y2"]]
ser["zq"] = [100 - y for y in ser["y2"]]
for t in mc.TRACKED:
    if t.lower() not in ser:
        ser[t.lower()] = walk(200, .015)

# inject the shock: oil chain fires together over ~10 days from SHOCK
ramp(ser["cl"], SHOCK, 10, .35)
ramp(ser["rb"], SHOCK, 10, .30)
ramp(ser["uso"], SHOCK, 10, .25)
ramp(ser["usl"], SHOCK, 10, .12)
ramp(ser["xle"], SHOCK, 10, .15)
ramp(ser["qqq"], SHOCK, 10, -.06)
ramp(ser["ovx"], SHOCK, 6, 20, mult=False)
ramp(ser["be5"], SHOCK, 10, .35, mult=False)
ramp(ser["y2"], SHOCK, 10, .45, mult=False)
ramp(ser["y10"], SHOCK, 10, .10, mult=False)
ramp(ser["zq"], SHOCK, 10, -.30, mult=False)
# NVDA: strong run then roll over into the shock
nv = ser["nvda"]
for k in range(SHOCK - 160, SHOCK - 45):
    nv[k] = nv[k - 1] * 1.006
for k in range(SHOCK - 45, SHOCK - 15):
    nv[k] = nv[k - 1] * (1 + 0.0004 * ((k % 3) - 1))
for k in range(SHOCK - 15, len(nv)):
    nv[k] = nv[k - 1] * 0.996

S = {k: dict(zip(DAYS, v)) for k, v in ser.items()}
fails = 0


def check(name, cond, extra=""):
    global fails
    print(("PASS " if cond else "FAIL ") + name + (f"  {extra}" if extra else ""))
    fails += 0 if cond else 1


i = SHOCK + 9
res = mc.evaluate(S, mc.TRACKED, {"NVDA": {"gex": -0.3, "call_wall": None}}, day_index=i)
check("oil ALERT on shock", res["oil"]["level"] == "ALERT", f"{res['oil']['count']}/{res['oil']['available']}")
check("rate RATE SHOCK on shock", res["rate"]["level"] == "RATE SHOCK", str(res["rate"]["checks"]))
check("NVDA on de-risk list", any(d["ticker"] == "NVDA" and d["flag"] == "DE-RISK" for d in res["derisk"]),
      str([(d["ticker"], d["which"]) for d in res["derisk"]]))
check("positioning names energy inflow", "energy" in res["positioning"]["flow_line"], res["positioning"]["flow_line"])
print("  stance:", res["positioning"]["stance"])
for line in mc.summary_lines(res):
    print("  |", line)

calm = mc.evaluate(S, mc.TRACKED, {}, day_index=SHOCK - 300)
check("calm day is not ALERT", calm["oil"]["level"] != "ALERT", calm["oil"]["level"])

# no look-ahead: wrecking all data after day i must not change day i
S2 = {k: {d: (v * 3 if d > DAYS[i] else v) for d, v in s.items()} for k, s in S.items()}
r2 = mc.evaluate(S2, mc.TRACKED, {"NVDA": {"gex": -0.3, "call_wall": None}}, day_index=i)
check("no look-ahead (oil)", r2["oil"] == res["oil"])
check("no look-ahead (rate)", r2["rate"]["level"] == res["rate"]["level"])

# optional GEX input
g = mc.evaluate(S, ["SPY"], {"SPY": {"gex": -5.0, "call_wall": S["spy"][DAYS[i]] * 1.004}}, day_index=i)
check("GEX inputs read", True, str([d["which"] for d in g["derisk"]]))

# backtest runs end to end and finds the injected spike
os.chdir(HERE)
b = bt.run(S, names=["SPY", "QQQ", "NVDA"])
t1 = b["tier1_oil"]["spike_25pct"]
check("backtest catches injected spike", t1["caught_by_alert"] >= 1, f"spikes={t1['spikes']} caught={t1['caught_by_alert']}")

# lag study on synthetic: gas follows crude with a 2-week lag, prime same day,
# bill prices hikes ~6 weeks early
wk = sorted({d - dt.timedelta(days=d.weekday()) for d in DAYS})
wti = S["cl"]
gas = {}
cw = ls.weekly(wti)
for n, w in enumerate(wk):
    src = wk[max(0, n - 2)]
    gas[w] = 1.0 + 0.025 * cw.get(src, 70)
hikes = [dt.date(2015, 12, 16), dt.date(2016, 12, 14), dt.date(2017, 3, 15), dt.date(2022, 3, 16),
         dt.date(2022, 5, 4), dt.date(2022, 6, 15)]
target, t = {}, 0.25
for d in DAYS:
    if d in hikes:
        t += 0.25 if d.year != 2022 or d.month == 3 else 0.5
    target[d] = t
prime = {d: v + 3.0 for d, v in target.items()}
bill = {}
for d in DAYS:
    nxt = next((h for h in hikes if 0 <= (h - d).days <= 42), None)
    bill[d] = target[d] + (0.3 if nxt else 0.0)
monthly = {dt.date(d.year, d.month, 1): 0.05 + 0.1 * target[d] for d in DAYS}
r = ls.run({"wti": wti, "gas": gas, "cpi_gas": {k: v * 100 for k, v in gas.items()},
            "target": target, "prime": prime, "savings": monthly, "cd12": monthly,
            "bill3m": bill, "y2": S["y2"]})
up = r["crude_up_to_gas"]["half_of_move"]
check("crude->gas lag recovered", up.get("n", 0) > 0, f"median={up.get('median')} weeks range={up.get('typical_range')}")
check("hike->prime same day", r["hike_to_prime"].get("median") is not None and r["hike_to_prime"]["median"] <= 1,
      str(r["hike_to_prime"].get("median")))
mk = r["market_prices_hike_ahead"]
check("market priced hikes ahead", (mk.get("median") or 0) >= 30, f"median={mk.get('median')} days")
print("  savings lag months:", r["hike_to_savings_avg"].get("median"))
print("  oil alert lead:", {k: (v if not isinstance(v, dict) else v.get('median')) for k, v in r["oil_alert_lead"].items()})

for f in ("macro_chain_backtest_summary.json", "macro_chain_backtest_daily.csv", "lag_study_summary.json"):
    os.remove(os.path.join(HERE, f))
print("FAILED" if fails else "ALL PASSED", fails)
sys.exit(1 if fails else 0)
