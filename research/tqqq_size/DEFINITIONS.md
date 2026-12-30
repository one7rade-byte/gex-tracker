# B2 TQQQ sleeve SIZE — written definitions (2026-12-30)

Question: how big can a TQQQ sleeve be (rest in an index core) before the worst drawdown is one Simon can't live with,
and does any livable size beat buy-and-hold SPY?

Data, TQQQ models, Book/tax bookkeeping, "hold" and "annual" rules and "same"/"next" execution are EXACTLY as in
research/tqqq_sleeve/DEFINITIONS.md (B1), reused by importing research/tqqq_sleeve/sleeve_rebalance_study.py
(load, tqqq_sim_rets, real_rets, run, bh). End date for every path: 2026-12-24 (last real TQQQ close).

Grid: core in {spy, qqq}; w in {0, 0.05, 0.10, 0.15, 0.20, 0.25, 0.33, 0.50}; rule in {hold, annual}; exe in {same, next}.
w=0 means the core alone (same as buy-and-hold of the core).
Paths: P1999 = 1999-03-10 start, sim TQQQ; P2000 = 2000-01-03 start, sim; P2010 = 2010-02-11 start, real TQQQ.
Cost stress: sim with an extra 1.0%/yr drag (r_T -= 0.01/252) on P1999.

SPY episodes (independent bear markets): from SPY closes (flow_history, rows with both spy and qqq, from 1999-03-10),
running peak; an episode starts at a peak that is followed by a close >= 15% below it before a new high; trough = lowest
close before the next new high; recovery = first close >= that peak (or 2026-12-24 if none).
Episode drawdown of a portfolio (or SPY): max drawdown of its daily value inside [peak_idx - 63 sessions, recovery_idx],
with the running peak reset at the window start (first window clipped to the path start).

Livable bar (Simon's example "no worse than SPY's 2022 -25% plus 10 points", generalised): in EVERY episode the path
covers, portfolio episode DD >= SPY episode DD - 0.10. Sensitivity: -0.05 and -0.15. Absolute variant: 2022 episode DD >= -0.35.
Max livable w = largest grid w (with every smaller w also passing) that meets the bar on that path/core/rule/exe.

Fresh start at the peak (path-independent): start a new portfolio at weight w at each episode's SPY peak date, run to the
episode's recovery date; report DD vs SPY over the same window (sim TQQQ for all episodes so pre-2010 is comparable;
real TQQQ also reported for 2018+ episodes).

Rolling: starts = first session of each year 2000..2016, horizon 10 years (as B1), sim. Report how often each config's
end value beats SPY buy-and-hold over the same window, and the worst window DD.

Leave-one-episode-out: recompute max livable w on P1999 with each episode excluded from the bar in turn.
Tax: B1 rules (35% ST <252 sessions, 15% LT, FIFO, loss bank, liquidate at end). Benchmarks taxed at 15% LT on the gain.
