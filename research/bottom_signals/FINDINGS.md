# Bottom signals and the Ackman fingerprint: findings (run 2026-12-18)

> **Independent audit 2026-12-25: conclusions do NOT hold.** Capitulation day fails its own bar once the open episode closes (its low is 2026-12-15, 16 sessions after the 11-20 fire, so near-low becomes 3/8 = 38%); fails 2000-2010 (near-low 17%) and 2000-2026 (31%); passes in only 7 of 72 nearby threshold settings; and against an episode-weighted baseline (60d median about +10.2%) it clears nothing. The Ackman fingerprint only shows his dates were near lows (all 16 episode lows sit in the bottom 21% for RSI). Status: rejected. Nothing promoted.

Data: SPY, VIX, VIX3M, HYG, IEF daily from Yahoo (2007 to 2026-12-18, about 5,000 days); SqueezeMetrics DIX and GEX (3,933 days, 2011-05 to 2026-12-18). Drawdown = SPY 8%+ below its 252-day closing high. Since 2011: 570 drawdown days in 17 episodes (16 closed, the current one open). Script: `bottom_signals_study.py`; log: `decision_log.tsv`; raw numbers: `results.json`.

Caveats that apply to everything below: 16 closed episodes is a small sample; signals are measured at the signal-day close (acting at the next open would be slightly worse); Ackman's dates come from a fan video, are unverified and hand-picked (the misses would not be in a viral chart). No second-model review yet.

## 1. What Ackman's six dates share (percentile among the 570 drawdown days)

| Date | RSI14 | VIX/VIX3M | Close in day's range | DIX (dark-pool buying) | GEX | Further drop next 30d |
|---|---|---|---|---|---|---|
| 2020-03-18 | 32.9 (12th) | 1.05 (85th) | 0.59 | 35.4% (1st) | 34th | -6.6% |
| 2022-09-30 | 28.7 (5th) | 0.99 (68th) | 0.02 (4th) | 48.6% (73rd) | 2nd | -0.2% |
| 2025-04-04 | 23.5 (2nd) | 1.23 (98th) | 0.01 (4th) | 42.7% (11th) | 5th | -1.7% |
| 2026-03-27 | 28.5 (5th) | 1.06 (88th) | 0.10 (17th) | 41.5% (6th) | 0th | -0.3% |
| 2026-11-20 | 24.8 (3rd) | 1.16 (95th) | 0.10 (16th) | 38.8% (2nd) | 4th | -0.2% |
| 2026-12-16 | 36.0 (19th) | 0.97 (54th) | 0.77 | 41.3% (6th) | 38th | 0.0% |

- Shared: deeply oversold. RSI in the bottom 19% of drawdown days on all six, bottom 5% on four.
- Usually: an inverted VIX curve (4 of 6 at or above the 85th percentile), a close near the day's low (4 of 6), very negative GEX (4 of 6). Four of six were weekend posts after an ugly Friday.
- Not whale buying: DIX was LOW on 5 of 6 (dark-pool selling, not buying). He calls "cheap" at peak selling pressure, not after visible accumulation.
- Drawdown depth varies from -8.6% to -29%. Depth is not his trigger; short-term exhaustion is.
- Conclusion: everything his dates share is public. What he adds is valuation work and prime-broker positioning (hedge-fund deleveraging), which we cannot see directly.

## 2. Signals vs the preregistered bar

Baseline (buy on any drawdown day): 60-day median +6.7%, near-low rate 13%, median further drop -3.7% (worst -27.4%).

| Signal | Fires (episodes) | Lows caught | Near-low | 60d median | Further drop, median / worst | Verdict |
|---|---|---|---|---|---|---|
| Capitulation day (vol >=2x, down >=2%) | 8 (6) | 3/16 | 43% | +11.3% | -1.7% / -24.6% | PASS (narrow); REJECTED on audit |
| Panic reversal (gap down >=2%, close top 30%, vol >=1.5x) | 6 (5) | 3/16 | 50% | +9.0% | -2.5% / -24.3% | fail: 5 episodes, needs 6 |
| Any 2 signals in 3 days | 35 (12) | 9/16 | 29% | +9.9% | -1.7% / -24.3% | fail: near-low |
| Credit not confirming | 16 (8) | 6/16 | 38% | +7.3% | -2.6% / -16.2% | fail: 60d, near-low |
| DIX >= 45% (dark-pool buying) | 57 (12) | 6/16 | 11% | +7.8% | -4.0% / -25.3% | fail: early, deeper drops than baseline |
| GEX divergence | 28 (13) | 7/16 | 25% | +6.9% | -4.2% / -25.3% | fail |
| VIX term flip back below 1 | 7 (5) | 0/16 | 0% | +7.8% | -3.3% / -11.5% | fail: fires after the low |

- Capitulation day is the only pass, and it is fragile: 7 closed fires, 3 near the low. One fire going the other way drops it under the bar. It catches only 3 of 16 lows (rare, not a full bottom detector). Its worst case is 2020-02-27: -24.6% further before the low.
- It fired on 2026-11-20, the day the regime signal said DEFENSIVE. The Dec 15 retest closed 0.2% lower, then SPY rallied.
- The GEX divergence that lined up with the two 2026 lows does not hold up over 13 episodes (25% near-low, deeper drops than baseline). Yesterday's 2-episode hypothesis is rejected.
- Dark-pool buying (DIX) is early: it shows up throughout drops, not at the turn.

## Status
Rejected after the independent audit (see the top). Nothing promoted. If revisited: compare against one random drawdown day per episode, test next-open entry, test "first day below -8%" as its own rule, and commit input data hashes so the run can be reproduced.
