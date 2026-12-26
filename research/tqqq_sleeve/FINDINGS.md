# B1: trim a TQQQ sleeve back to target vs hold (2026-12-26) — REJECTED

Question: with a TQQQ sleeve at target w and the rest of the money in QQQ (SPY as a variant), does selling TQQQ back to w when gains push it to m*w (say 33% -> 50%) beat holding? Also compared: a two-way band and an annual rebalance. Definitions: DEFINITIONS.md. Code: sleeve_rebalance_study.py -> results.json.

Data: QQQ/SPY closes (flow_history.csv, price only, 1999-03-10..2026-12-24). Real TQQQ closes from TradingView (tqqq_tradingview.csv, 2010-02-11+). Simulated TQQQ = 3x QQQ minus the 0.95% fee and 2x the 3-month T-bill. From 2010 the simulation ends at 201.7x against 252.0x for real TQQQ. It runs about 2-3%/yr low in 2010-16 because it misses dividends, and within about 1%/yr from 2023.

| Start, w=33%, QQQ core | hold | trim at 1.5x | annual 2-way | QQQ | SPY |
|---|---|---|---|---|---|
| 2010-02-11, real TQQQ | 93.6x / -77.9% | 49.1x / -54.1% (4 trims) | 56.0x / -51.3% | 15.6x / -35.6% | 6.85x / -34.1% |
| 1999-03-10, sim | 9.36x / -93.1% | 12.24x / -90.1% (1 trim) | 28.0x / -94.0% | 13.33x / -83.0% | 5.73x / -56.5% |
| 2000-01-03, sim | 4.91x / -89.3% | same as hold (no trim ever) | 10.16x / -94.0% | 7.19x / -83.0% | 5.09x / -56.5% |

In a taxable account from 2010 (real TQQQ, w33), hold is 79.7x after tax and trim is 39.6x. The recompute checker got 39.0x for trim, with a slightly different tax sizing.

What happened under checking:
- Trimming costs return in a bull run and shrinks the drawdown, but the drawdown saving depends on individual trades. Skip one trim and wait for the sleeve to fall back to target before the rule acts again (2010, real TQQQ): skipping the 2013 trim gives exactly the hold result (93.6x / -77.9%). Skipping the 2014 trim gives 69.0x / -74.6%, skipping 2018 gives 55.2x / -69.3%, and skipping 2021 gives 49.1x / -62.1%. Across trim points of 1.2x to 2.5x, max drawdown swings from -52% to -67%, and end value doesn't move steadily with the trim point.
- From 1999, trim beats hold only because of one sale on 1999-12-20. Trim points of 1.9x and up never sell.
- In 17 overlapping 10-year windows (2000..2016 starts; about 2.7 independent decades), trim beat hold in 2 windows, lost in 8 and tied in 7 (the rule never fired).
- At the same w, the annual two-way rebalance beat the one-way trim on both end value and drawdown at 7 of 8 weights on the 2010 paths. Annual beat hold in 12 of 17 rolling windows. But annual is sensitive to timing: same-close and next-day execution differ by up to 15%. On the 1999/2000 paths it also bought TQQQ all the way down through 2000-02, which gave a -94% drawdown.
- No TQQQ sleeve of 33% is livable through a 2000-02 bust: every rule falls 87-97%. The -51% to -54% figures exist only because the 2010+ path skips both the dot-com crash and 2008.
- Real TQQQ (with its fund economics) against price-only QQQ/SPY tilts the result toward hold by about 0.7%/yr. The simulated 2010 path ranks the same, so this doesn't change the verdict.

Verdict: no one-way trim rule. The sleeve's starting size matters more than any trim rule (see B2). Annual two-way rebalancing is a separate hypothesis, folded into B2. It is not proven: one history, timing-sensitive, and it averages down a 3x fund in a bust.

Checkers: (1) the from-scratch recompute matched every pre-tax number exactly. (2) The method audit found no look-ahead and correct tax bookkeeping. It found that the first leave-one-out test was degenerate (fixed, numbers above) and that "hold is dominated 29/32" was a grid artefact: 9/32 at the same w. It recommended REJECTED.
