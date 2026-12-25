# Rotate TQQQ back into the index after a recovery? (2026-12-25)

Plan tested: buy TQQQ at the deep-drop trigger, rotate to QQQ on recovery (at the old high, at 2x, or after 12 months), repeat at the next trigger. Simulated TQQQ from QQQ closes since 1999. 6 triggers; 4 completed cycles after 2000 (2018, 2020, 2022, 2025).

First read (simple model): from 2010, rotate at 2x $90 vs hold $67 vs QQQ $14.5; from 2000 every TQQQ loop wiped out ($1-2) vs QQQ $7.

Independent checks (recompute + audit): the rotation edge does NOT hold.
- With real borrowing costs (model tracks real TQQQ within ~2.5%/yr), rotate-at-2x ties hold on a same-close switch and loses on a next-day switch ($46 vs $56).
- The exit multiple has no plateau (1.5x to 4x swings $32-$115): picked after seeing results.
- 4 cycles on one path; removing any of three flips the ranking.
- Taxable account: short-term gains make rotation the worst after tax. Roth only.
- What holds: position size is the real risk control. A 2000-style bust takes any TQQQ sleeve below QQQ-only; full-pot TQQQ went to about -99.9%. A 33% sleeve from 2010 roughly doubled QQQ with a worst drop of -48% vs -36%.

Dashboard: status line only (QQQ change since entry, keep TQQQ a small slice, rotate in the Roth). No rotate signal, no backtest edge claimed.
