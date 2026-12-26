# B1 TQQQ sleeve rebalance — written definitions (2026-12-26)

Portfolio starts at $1: weight w in TQQQ, 1-w in the core (QQQ; SPY as a variant). No cash, no contributions.

Data (all in repo, price only, no dividends):
- flow_history.csv: columns date, spy, qqq. Use only rows where both qqq and spy are non-empty (QQQ starts 1999-03-10). Daily return = close/prev row close - 1 over consecutive usable rows.
- yield_curve.csv: y3m (3-month Treasury, percent). Forward-fill to the flow_history dates; use the PREVIOUS row's value for day k's cost.
- research/tqqq_sleeve/tqqq_tradingview.csv: real TQQQ closes (TradingView, split-adjusted only), 2010-02-11..2026-12-24.

TQQQ models:
- sim: r_T(k) = max(-1, 3*r_QQQ(k) - (0.0095 + 2*y3m(k-1)/100)/252).
- real: r_T(k) = TQQQ close(k)/TQQQ close(k-1) - 1 on the same flow_history row sequence.

Rules (weight = TQQQ value / total, checked at each close after that day's returns):
- hold: never trade.
- trim_m: if weight >= m*w, sell TQQQ so weight = w, put the proceeds in the core. One-way only.
- band_m: trim_m, plus if weight <= w/m, sell core to bring TQQQ back to w.
- annual: on the first session of each calendar year (year of date differs from the previous row), rebalance to w in either direction.
- Execution "same": at the triggering close. "next": the trigger is seen at close k; at close k+1 rebalance to w (direction by the weight then).

Metrics: end value (multiple of $1), CAGR (calendar days/365.25), max drawdown of the daily total value (peak from the start).
Benchmarks: SPY and QQQ buy-and-hold from the same start date (price only).
Taxable: FIFO lots; gains on sales taxed at 35% if the lot is held < 252 sessions, else 15%; realized losses bank and offset later gains; tax comes out of the sale proceeds; everything liquidated at the end under the same rules.

Starts: 1999-03-10 (sim), 2000-01-03 (sim), 2010-02-11 (sim and real); all end at 2026-12-24.
Rolling: first session of each year 2000..2016, 10-year horizon (end = last session before the first session of year+10), sim, QQQ core, w=0.33.
