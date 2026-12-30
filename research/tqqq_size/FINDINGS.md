# B2: how big a TQQQ sleeve can be under a livable drawdown (2026-12-30) — WORTH WIRING IN as a sizing guide (awaiting Simon)

Definitions: DEFINITIONS.md. Code: sleeve_size_study.py -> results.json (reuses the B1 engine in research/tqqq_sleeve/).

Livable bar (Simon's example "no worse than SPY's 2022 -25% plus 10 points", generalised): in every SPY bear episode
(>=15% close-to-close; 6 since 1999: 2000-02, 2007-13 window (contains 2011), 2018Q4, 2020, 2022, 2025) the portfolio's
drawdown is no worse than SPY's own drawdown in that episode minus 10 points.

## Answer
With an SPY core and one rebalance a year (first session of the year), **5% TQQQ (cutoff about 7%)** is the most that
keeps every episode, including a 2000-02 Nasdaq crash, within SPY minus 10 points. **15% (cutoff about 18%)** holds only
for 2022-type bears (and on the real-TQQQ 2010+ path). All livable sizes beat SPY after tax. They beat a plain QQQ tilt
only on the simulated long path. A sleeve left to drift (no rebalance) fails the bar at every size on the 2010+ path.

## Numbers
| Path | Config | End | CAGR | Max DD | After tax |
|---|---|---|---|---|---|
| 1999-03-10 sim | SPY buy-and-hold | 5.73x | 6.48% | -56.5% | 5.02x |
| 1999-03-10 sim | SPY + 5% TQQQ, annual | 8.13x | 7.83% | -62.0% | 6.65x |
| 1999-03-10 sim | SPY + 10% TQQQ, annual | 11.05x | 9.03% | -67.7% | 8.55x |
| 1999-03-10 sim | SPY + 15% TQQQ, annual | 14.43x | 10.08% | -72.8% | 10.69x |
| 1999-03-10 sim | QQQ buy-and-hold | 13.33x | 9.77% | -83.0% | 11.48x |
| 2010-02-11 real | SPY buy-and-hold | 6.85x | 12.08% | -34.1% | 5.97x |
| 2010-02-11 real | SPY + 5% TQQQ, annual | 9.16x | 14.04% | -36.3% | 7.66x |
| 2010-02-11 real | SPY + 15% TQQQ, annual | 15.76x | 17.76% | -40.6% | 12.35x |
| 2010-02-11 real | SPY + 5% TQQQ, hold | 19.10x | 19.11% | -64.0% | 16.39x |
| 2010-02-11 real | QQQ buy-and-hold | 15.59x | 17.69% | -35.6% | 13.40x |

- Binding case: 2000-02. SPY + 10% annual falls -63.0% vs a bar of -59.1% (misses by 3.9 pts; survives the Jan-2000
  data-glitch patch and +1%/yr extra cost). 5%: -56.5%.
- QQQ core fails at every size, even 0%: -83.0% in 2000-02. On the 2010 path QQQ alone misses by 0.2 pt in 2022.
- Next-day execution: same max w. P1999 5% annual next-day 7.88x / -62.6%.
- Leave-one-episode-out (P1999): drop 2000-02 -> 15%; drop any other -> 5%. **The 5% cap rests on one simulated episode.**
- Bar sensitivity (P1999): -5 pts -> 0%, -10 -> 5%, -15 -> 10%; proportional 1.4x SPY DD -> 15%; absolute 2022 >= -35% -> 15%.
- Rolling 10y (sim, 17 overlapping, ~2.7 independent): 5% beats SPY in 16/17 (median 1.154x, worst 0.941x 2000 start,
  2001 start a near-tie 1.004x); 10% 15/17 (median 1.321x, worst 0.873x).
- Fresh start at each SPY peak, 5% annual: 2000 -55.6%, 2007 -59.1%, 2018 -22.0%, 2020 -35.9%, 2022 -28.0%, 2025 -20.9%.
  Through 2000-07 the 5% sleeve ends at 0.92x vs SPY 1.00x; through 2007-13 annual rebalancing gains (10%: 1.08x vs 1.00x).
- 2011 (nested inside the 2007-13 window, not tested by the 2010 path bar) checked separately by the auditor: real TQQQ
  annual 5% -20.6%, 15% -23.0%, 25% -25.3% vs bar -29.4%. No change.
- Unlevered control (auditor): P1999 30% QQQ tilt 8.03x / -62.9% (fails 2000-02); 15% QQQ 6.85x / -59.3%. So on the long
  path 5% TQQQ beats an equal-risk QQQ tilt. On 2010 real, 45% QQQ 10.13x / -31.3% beats 5% TQQQ 9.16x / -36.3% on both.

## Caveats
- One market history; only 2 deep episodes (2000-02, 2007-09), both on simulated TQQQ. P2000 is not independent of P1999
  (annual rebalancing resets to w on 2000-01-03).
- Grid is coarse (5-pt steps); cutoffs interpolated.
- Tested rule = always-held sleeve rebalanced every January. It is NOT Simon's "TQQQ only in deep drops"; that needs its own test.
- Tax: 252-session long-term test is slightly generous vs the US >1-year rule; no $3k/yr loss limit. Small; the after-tax lead holds.
- Price-only series. Jan 5-7 2000 QQQ/SPY prints look wrong (immaterial: -62.98% -> -63.14% at 10%).

## Checkers
1. Recompute (own code from DEFINITIONS.md only): every number matched (episodes, P1999 w5/10/15 incl. all episode DDs,
   next-day 7.8808/-0.6255, after tax 6.6495, P2010 15.7629/-0.4055, hold w5 19.1008/-0.6397, max livable w, LOO, rolling).
2. Method audit: no look-ahead; one code bug (rolling tie counted as a win; fixed, w>0 unaffected); asked for 2011 check,
   coarse-grid, bar-sensitivity, QQQ-control and rule-mismatch notes (added). **Recommended: worth wiring in as a sizing
   guide for Simon's approval, presented as a range.**
