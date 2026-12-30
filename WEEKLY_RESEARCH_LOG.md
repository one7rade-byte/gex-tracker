# Weekly Research Log

## 2026-12-30 — B2: best TQQQ sleeve size for a drawdown Simon can live with

**VERDICT: WORTH WIRING IN as a sizing guide, awaiting Simon (suggestions.json S6 on PR branch claude/pr-tqqq-sleeve-size). No signal or dashboard change.** With an SPY core and one rebalance a year, **5% TQQQ (cutoff about 7%)** is the largest sleeve that keeps every SPY bear since 1999, including 2000-02, within SPY's drawdown minus 10 points. **15% (cutoff about 18%)** passes only for 2022-type bears and on the real-TQQQ 2010+ path. A drifting (never rebalanced) sleeve fails at every size from 2010. A QQQ core fails at every size, even with 0% TQQQ (QQQ alone fell -83.0% in 2000-02).

**Data and method** (`research/tqqq_size/`: `sleeve_size_study.py`, `DEFINITIONS.md`, `results.json`, `FINDINGS.md`; reuses the B1 engine):
- Same data as B1: price-only QQQ/SPY (flow_history.csv), sim TQQQ = 3x QQQ − (0.95% fee + 2×3m T-bill), real TQQQ (TradingView) from 2010-02-11. End 2026-12-24.
- Grid: core SPY or QQQ; w 0/5/10/15/20/25/33/50%; hold vs annual 2-way rebalance; same-close and next-day. Paths 1999-03-10 (sim), 2000-01-03 (sim), 2010-02-11 (real), plus +1%/yr TQQQ cost stress.
- Bar: 6 SPY episodes (≥15%): 2000-02, 2007-13 window (contains 2011), 2018Q4, 2020, 2022, 2025. Portfolio episode DD ≥ SPY episode DD − 10 pts in every one.

**Results** (SPY core, annual, same close; end / CAGR / max DD / after tax):

| Path | Config | End | CAGR | Max DD | After tax |
|---|---|---|---|---|---|
| 1999 sim | SPY | 5.73x | 6.48% | −56.5% | 5.02x |
| 1999 sim | +5% TQQQ | 8.13x | 7.83% | −62.0% | 6.65x |
| 1999 sim | +10% TQQQ | 11.05x | 9.03% | −67.7% | 8.55x |
| 1999 sim | QQQ | 13.33x | 9.77% | −83.0% | 11.48x |
| 2010 real | SPY | 6.85x | 12.08% | −34.1% | 5.97x |
| 2010 real | +5% TQQQ | 9.16x | 14.04% | −36.3% | 7.66x |
| 2010 real | +15% TQQQ | 15.76x | 17.76% | −40.6% | 12.35x |
| 2010 real | +5% TQQQ, hold | 19.10x | 19.11% | −64.0% | 16.39x |
| 2010 real | QQQ | 15.59x | 17.69% | −35.6% | 13.40x |

- **Binding episode: 2000-02.** +10% falls −63.0% vs bar −59.1% (misses by 3.9 pts; robust to the Jan-2000 bad prints and to +1%/yr extra cost). +5%: −56.5%.
- **Leave-one-episode-out:** drop 2000-02 → 15%; drop any other episode → 5%. The 5% cap rests on ONE simulated episode.
- **Bar sensitivity:** −5 pts → 0%, −10 → 5%, −15 → 10%; proportional (1.4× SPY's DD) → 15%; literal "2022 no worse than −35%" → 15%.
- **Next-day execution:** same max w; +5% 7.88x / −62.6%.
- **Rolling 10y** (17 overlapping, ~2.7 independent): +5% beats SPY 16/17 (median 1.154x, worst 0.941x for the 2000 start; 2001 start a near-tie 1.004x); +10% 15/17 (median 1.321x, worst 0.873x).
- **Fresh start at each SPY peak, +5%:** 2000 −55.6%, 2007 −59.1%, 2018 −22.0%, 2020 −35.9%, 2022 −28.0%, 2025 −20.9%. Through 2000-07 the sleeve still lags (0.92x vs 1.00x at SPY's recovery); through 2007-13 annual rebalancing gains (+10%: 1.08x vs 1.00x).
- **Unlevered control** (auditor): long path, a 30% QQQ tilt gives 8.03x / −62.9% and fails 2000-02, so 5% TQQQ beats an equal-return QQQ tilt there. 2010 real: 45% QQQ 10.13x / −31.3% beats 5% TQQQ 9.16x / −36.3% on both. QQQ alone matches +15% TQQQ from 2010 with less drawdown → B4.

**Failure cases.** 2000-02: annual rebalancing keeps buying a 3x Nasdaq fund through a −83% QQQ decline. 2010+: a held sleeve drifts until 2022 costs −64% (5%) to −80% (50%).

**Checker verdicts.**
- (1) **Recompute** from DEFINITIONS.md only: every number matched (episodes, all episode DDs at 5/10/15%, next-day 7.8808/−0.6255, after tax 6.6495, 2010 15.7629/−0.4055, hold 19.1008/−0.6397, max livable w, LOO, rolling).
- (2) **Method audit:** no look-ahead. One bug (rolling ties counted as wins, e.g. SPY vs itself 11/17; fixed, w>0 unchanged). Added at its request: 2011 checked separately (real annual 15% −23.0% vs bar −29.4%), coarse grid / interpolated cutoffs, bar-sensitivity, QQQ control, P2000 not independent of P1999, tax simplifications (252-session LT, no $3k loss cap). **Recommended: worth wiring in as a sizing guide for Simon's approval, presented as a range.**

**Through Simon's rules:** this tests an always-held sleeve rebalanced each January. Rebalancing buys after down years ("buy low") and never sells into a drop mid-year. It is NOT "TQQQ only in deep drops"; a deep-drop-only sleeve needs its own sizing test (new B5). The guide: cap a standing TQQQ sleeve at 5% of the portfolio (15% only if he accepts a 2000-style bust beyond SPY −10), keep the core in SPY, rebalance once a year, never let it drift.

**Live check** (signal_performance_log through 12-29; event tracking_log through 12-29; SPY 12-29 close 736.27, 12-30 ~729.15):
- Regime 12-30 **BUY_WATCH** (composite 3.9, GEX −7.3B) after HOLD 12-22..12-29. Quick Action: "BUY ZONE: SINGLE BUY", 2/5 confirmations.
- **STRONG_BUY 20d n=23, 56.5%, +0.03 (unchanged).** 10d n=26, 57.7% / +0.80; new 12-14 10d **+5.41%**. 5d n=27 66.7% / +0.79. First December fire (12-04) resolves 20d ~2027-01-05; at 12-29 it is +1.0%.
- BUY_WATCH 20d n=33 63.6% / −0.18; HOLD 20d n=21 47.6% / −0.40 (11-27 HOLD +1.53, 11-30 +0.22).
- Event 2026-11-05 STABILIZING 6/6. Ledger: H/I (RSI<30, 690.43) **+6.62%** (max DD −0.22%); A/G +0.24%; confirmation entries B/C/F −2.24%, D/E −3.09%. Early/deep entries still ahead.
- **Buy plan:** Buy 1 (−8%, 716.76, hit 11-19) is +1.7% at ~729.15. Deep-drop switch (655.32) not hit; one buy in a normal correction, as intended. SPY −6.4% from the 10-06 high (779.09).
- No contradiction against a live rule.

**Caveats:** one history; 2 deep episodes, both simulated; price-only; tax rates assumed (35/15). agent-knowledge repo still not in this task's GitHub scope (AGENTS.md/playbooks/lessons unreadable); followed rule 9 from the task prompt.

## 2026-12-26 — B1: trim a TQQQ sleeve back to its target when gains push it past a trim point, vs holding

**VERDICT: REJECTED (no one-way trim rule). No signal change, no PR, nothing for suggestions.json.** Trimming gives up return in bull runs. The drawdown it saves comes from one or two individual trades, not from the rule. From 1999 its whole edge is one sale (1999-12-20). Annual two-way rebalancing looked better than trimming at the same weight. It is folded into B2 as a hypothesis, not a finding.

**Data and method** (`research/tqqq_sleeve/`: `sleeve_rebalance_study.py`, `DEFINITIONS.md`, `results.json`, `FINDINGS.md`):
- QQQ/SPY closes come from flow_history.csv (price only, 1999-03-10..2026-12-24).
- **Real TQQQ closes** come from TradingView (new file `tqqq_tradingview.csv`, 2010-02-11+, split-adjusted). Yahoo, Stooq and FRED all returned 403 from the sandbox.
- Simulated TQQQ = 3×QQQ − (0.95% fee + 2×3-month T-bill)/252. Since 2010 the sim ends at 201.7x vs 252.0x real (37.0% vs 38.8% CAGR). It runs about 2-3%/yr low in 2010-16 because it has no dividends, and within about ±1%/yr from 2023. Pre-2010 it is probably slightly optimistic (no swap spread).
- Rules: hold; trim at m×w back to w (m 1.25/1.5/1.75/2.0); two-way band 1.5; annual rebalance. Weights w 20/33/50% (5-50% on the frontier). Core QQQ or SPY. Execution same-close and next-day.
- Taxable: FIFO lots, 35% short-term (<252 sessions) / 15% long-term, loss bank, liquidated at the end.
- Starts 1999-03-10, 2000-01-03, 2010-02-11. Plus 17 rolling 10-year windows.

**Results** (QQQ core, w=33%, same close; end multiple / max DD):

| Start | hold | trim 1.5x | annual 2-way | QQQ | SPY |
|---|---|---|---|---|---|
| 2010-02-11 real TQQQ | 93.59 / −77.9% | 49.07 / −54.1% (4 trims: 2013-05, 2014-11, 2018-01, 2021-02) | 55.99 / −51.3% | 15.59 / −35.6% | 6.85 / −34.1% |
| 1999-03-10 sim | 9.36 / −93.1% | 12.24 / −90.1% (1 trim, 1999-12-20) | 28.02 / −94.0% | 13.33 / −83.0% | 5.73 / −56.5% |
| 2000-01-03 sim | 4.91 / −89.3% | = hold (never fires) | 10.16 / −94.0% | 7.19 / −83.0% | 5.09 / −56.5% |

- **After tax**, 2010 real w33: hold 79.70x, trim 39.58x (checker 38.96x; tax-sizing detail), QQQ 13.40x, SPY 5.97x.
- **SPY core**, 2010 real w33: hold 87.7x / −79.2%, trim 30.0x / −48.2%, annual 37.1x / −47.7%.
- **Trim point sensitivity** (2010 real w33): 1.25x 44.1/−53.0, 1.5x 49.1/−54.1, 1.75x 57.6/−51.0, 2.0x 61.6/−54.5. Over m 1.2-2.5 the drawdown runs −52% to −67%, not monotonic in m. From 1999: m 1.4→11.5x, 1.5→12.2, 1.6→13.2, 1.8→15.0, ≥1.9→9.4 (no sale).
- **Leave-one-trade-out** (2010 real; a skipped trim re-arms only after the sleeve falls back to target): skip 2013 → 93.6/−77.9 (= hold); skip 2014 → 69.0/−74.6; skip 2018 → 55.2/−69.3; skip 2021 → 49.1/−62.1. The drawdown control depends on each trade.
- **Rolling 10-year** (sim, w33): trim > hold in 2 windows (2003, 2013), < hold in 8 (2008-12, 2014-16), equal in 7 (never fired, 2000-02 and 2004-07). Annual > hold in 12/17; it loses for the 2000 and 2009-12 starts. These windows overlap: about 2.7 independent decades.
- **Same-close vs next-day:** trims on the 2010 path differ by <0.5%, 1999 QQQ core by up to 5%, 1999 SPY core by 11-12%. Band differs by up to 29% and annual by up to 15%.
- **Episodes:** 1 trim before 2010, 4 after, all on one 27-year history. The 1999 and 2000 paths share 97% of their days, and the 2010 real and 2010 sim paths are the same dates.

**Failure cases.**
- 2000-02: every w33 configuration fell 87-97%, and trim never fired from a 2000-01 start.
- 2009-12 starts: trim cost 27-42% of hold's end value. It sold TQQQ early in the bull run.
- 2013 start is the one real win: the trim came before the 2015-16 and 2018 drops.

**Checker verdicts.**
- (1) **Recompute** (own code from DEFINITIONS.md only): every pre-tax number matched exactly (hold 93.588, trim 49.069, annual 55.988, band 59.748; trade dates identical; rolling table identical). After-tax trim 38.958 vs my 39.58 (tax sizing ambiguity; hold 79.700 matches).
- (2) **Method audit:** no look-ahead and tax bookkeeping correct. It found two problems:
  - My first leave-one-out test was degenerate: it only delayed the trade. Fixed; the numbers above are the fixed version.
  - My "hold is dominated in 29/32 configs" claim was a grid artefact. It is 9/32 when the dominating config must be at the same w and actually trade, and 8 of those 9 are the single 1999 trade.
  - It also flagged a few suspicious 2000 QQQ prints (2000-01-07 +12.4% vs XLK +1.7%) that add noise to the sim dot-com path.
  - **Recommended REJECTED.**

**Through Simon's rules:** trimming at 1.5x is "bank gains into the index". It sounds prudent, but in this history it mostly sold TQQQ during long bull runs. It didn't reliably protect the next drop either: whether it helped depended on which trims happened to come before which crashes. The thing that actually controls risk is how big the sleeve is to begin with. At 33%, a 2000-style bust takes the whole portfolio down 87-97% whatever the rule. That is B2's question. Never exiting into a drop is unaffected: these trims all sell into strength.

**Live check** (signal_performance_log.csv exits through 12-24; event tracking_log through 12-24; SPY close 12-24 740.11):
- **STRONG_BUY 20d n=23, 56.5%, +0.03, worst −6.41 (unchanged since 12-15).** 10d n=25, 56.0% / +0.61. 5d n=27, 66.7% / +0.79; new entry 12-16 5d **+5.51%**.
- To 12-24, the four December STRONG_BUYs are all up: 12-04 +1.54%, 12-07 +2.75%, 12-14 +5.97%, 12-16 +6.32%. The first one resolves 20d on ~2027-01-05.
- BUY_WATCH 20d n=33 63.6% / −0.18. HOLD 20d n=19 42.1% / −0.53.
- The 12-10 CAUTION is 10d +5.31%. The 12-15 HOLD (688.89, the drawdown low) is 5d +5.81%. The labels called the low wrong-way, but this is one cluster.
- Regime 12-22..12-24 HOLD, composite 2.7 → 5.1; SPY 740.11 is back above its 200-day MA (737.04).
- Event 2026-11-05: STABILIZING 6/6. Ledger: H/I (RSI<30, 690.43) **+7.20%** (max DD −0.22%); A/G trigger close +0.78%; confirmation entries B/C/F −1.71%, D/E −2.57%. Seven weeks in, the early and deep entries still beat the confirmation entries.
- signal_review_summary: 4 buy opportunities since 2026-03-30 (03-30, 06-10, 07-29, 11-20); the regime label caught 50%.
- **Buy plan** (quick_action.json ladder, 12-24): Buy 1 (−8%, 716.76) hit 2026-11-19, now +3.27% at 740.23. Buy 2 / deep-drop switch (655.32, 5% under the first oversold close 689.81) not hit; the low was 688.57 on 12-15. Buy 3 (584.32, or 5 closes above the 50-day 738.61) not hit; mode NORMAL. That is one buy in a normal correction, as the plan intends.
- **No contradiction against a live rule.** The 12-14/12-16 RSI<40 fires keep supporting PR #9.

**Caveats:**
- All prices are price only. Real TQQQ against a price-only core tilts toward hold by about 0.7%/yr; the sim path gives the same ordering.
- There is one market history.
- Annual two-way rebalance was not the question tested, so its result is not a finding.
- The tax rates are assumptions (35/15).
- The agent-knowledge repo (AGENTS.md, playbooks, lessons) could not be read: this scheduled task's GitHub access covers only gex-tracker. I followed rule 9 (two checkers) from the task prompt.

## 2026-12-23 — P8e: whale-flow vetoes (V_OR / V_QC / V_RC / V_C) on RSI<40 STRONG_BUY fires, re-tested with the proxy extended through 2026-12-23

**VERDICT: REJECTED as vetoes (all four fail the pre-set bar). No signal change, no PR.** V_OR and V_C reverse in at least one era. V_RC is too rare to test (2 proxy days ever, both 2026-10). V_QC is the only one that looks good, and it looks good only in 2018+: there, the fires it would have blocked lost. But it reverses in 2010-17, and everything it added since the 12-02 test comes from the Oct-Nov 2026 fires that V_QC was designed to catch. It stays a **live-log hypothesis**. It has had zero out-of-sample fires since it was defined (12-04..12-22 STRONG_BUYs were all V_QC-off).

**What changed vs 12-02 / 11-28:** the deep log still ends 2026-08-21, so I spliced it. New `research/deep_proxy_extend.py` appends 2026-08-24..12-23 (86 rows): spy_close and vix from flow_history.csv, skew and composite from regime_log.csv. Checked on the 97-day overlap (2026-03-30..08-21): SPY/VIX identical (max diff 5e-08), SKEW identical, composite corr 0.9954, median diff 0.00, max |diff| 1.0, composite>=1 agreement 100%. Output `research/deep_proxy_extended.csv`. **This lifts the "deep log ends 2026-08-21" block for P11b and P12 too** (see Known open items). It is not a substitute for re-running deep_history_backtest.yml (live composite is computed intraday), but it's close enough to locate gate crossings.

**Method** (`research/p8e_whale_veto_retest.py`; `_output.txt`, `_results.json`). Fire sets as P8(c): SB40 = composite≥1 & VIX>17 & SKEW>138 & simple-avg RSI14<40 (PR #9 rule, no GEX leg); SBX40 = no SKEW; SB (RSI<50, live rule) for reference. Vetoes from flow_history 10d ratio changes. Days without flow data are never vetoed (so SBX40 here starts 2007-04). Bar fixed before running: (1) suppressed fires worse on fwd20 AND MAE20 in SBX40 2007-09, 2010-17, 2018+ and SB40 2018+; (2) month-block bootstrap 95% CI of kept−suppressed fwd20 > 0 in SBX40 2018+; (3) ≥60% of suppressed months losing (SBX40 2018+). Fallback "label" bar: MAE worse in all 4 cuts and MAE CI > 0. 2018+ includes the splice; fires whose 20d window is still open are excluded (2 in SBX40/SB40: 12-14, 12-16).

**Results** (kept vs suppressed: n / hit / fwd20 / MAE20 / P(MAE20≤−5); base 2018+ = 66.0% / +0.97 / −2.72 / 18.6%):

| Veto | cut | % fires suppressed | kept | suppressed | CI fwd20 (kept−supp) |
|---|---|---|---|---|---|
| V_OR | SBX40 2007-09 | 48.4% | 47 / 42.6% / −1.47 / −4.68 / 44.7% | 44 / 54.5% / **−0.15** / −4.07 / 38.6% | [−4.66, +2.73] |
| V_OR | SBX40 2010-17 | 29.6% | 140 / 77.9% / +2.22 / −2.28 / 11.4% | 59 / 71.2% / **+2.78** / −2.11 / 16.9% | [−3.11, +1.95] |
| V_OR | SBX40 2018+ | 52.0% | 81 / 80.2% / +2.93 / −2.56 / 17.3% | 90 / 58.9% / +0.36 / −3.29 / 26.7% | [−0.01, +4.84] |
| V_OR | SB40 2018+ | 37.1% | 37 / 89.2% / +3.33 / −2.61 / 18.9% | 23 / 60.9% / +0.68 / −2.69 / 34.8% | [−1.07, +5.69] |
| V_QC | SBX40 2007-09 | 20.9% | 72 / 50.0% / −0.58 / −4.35 / 41.7% | 19 / 42.1% / −1.76 / −4.52 / 42.1% | [−2.46, +7.08] |
| V_QC | SBX40 2010-17 | 2.5% | 194 / 75.3% / +2.36 / −2.29 / 13.4% | 5 / **100% / +3.29 / −0.03** / 0.0% | [−2.15, +0.35] |
| V_QC | SBX40 2018+ | 8.7% | 156 / 72.4% / +1.92 / −2.77 / 19.9% | 15 / 33.3% / −1.93 / −4.77 / 46.7% | **[+0.20, +7.07]** |
| V_QC | SB40 2018+ | 8.1% | 55 / 85.5% / +2.91 / −2.23 / 20.0% | 5 / 0.0% / −4.29 / −7.23 / 80.0% | [+3.64, +9.99] |
| V_RC | SBX40/SB40 2018+ | 1.2% / 3.2% | — | 2 days, 1 month (2026-10) | n/a |
| V_C | SBX40 2010-17 | 77.4% | 45 / 64.4% / +1.09 / −3.02 | 154 / 79.2% / **+2.76** / −2.00 | [−4.26, +0.87] |
| V_C | SBX40 2018+ | 39.9% | 104 / 67.3% / +1.30 / −3.11 | 67 / 71.6% / **+2.02** / −2.69 | [−3.33, +1.75] |

Pass bar: V_OR fails (1) (reverses 2007-09 and 2010-17), (2) (CI touches zero), (3) (29.6% losing months). V_QC fails (1) (2010-17 reverses, n=5 in 2 months) and (3) (54.5% of 11 months losing); passes (2). V_C reverses in 2010-17 and 2018+. V_RC untestable. Label fallback fails for all four (2010-17 MAE reverses for V_QC and V_OR).

- **V_QC's 2018+ edge is in-sample.** On 12-02 (deep log to 08-21) SBX40 2018+ suppressed was n=12, −1.03 vs kept +2.04, and SB40 had 2 suppressed days (2018-11). The splice added 3 suppressed days, 10-23, 10-26 and 11-02 (−9.23 / −5.63 / −1.74), which are the Oct-Nov 2026 losers V_QC was built from. SB40's 0/5 and its tight CI rest on 2018-11 plus those 3 days. Suppressed months, SBX40 2018+: 2018-04 +2.73, 2018-10 +3.06, 2018-11 −10.08, 2019-05 +2.86, 2019-06 +7.68, 2022-01 +0.15, 2022-02 −3.23, 2025-02 −3.07, 2026-02 −1.27, 2026-10 −7.43, 2026-11 −1.74. That's 6 losers and 5 winners.
- **V_OR blocks half of 2018+ fires.** In the live record it would have vetoed 6 of the 10 June–July 2026 winners (06-10, 07-23..07-29, avg 20d +3.79) along with 9 of the Oct–Nov losers. Live split: V_OR on n=15, 40.0% / −0.93 / MAE −4.65; off n=8 (20d), 87.5% / +1.58 / −1.17. That's 2 regimes, not 23 tests.
- **Failure cases.** Suppressed winners: V_QC 2019-06 (+7.68), 2010-17's 5 days (all +); V_OR 2019-08 (7 days, +3.91), 2022-03 (+6.05), 2021-03 (+6.37). Kept losers: V_QC kept 10-30 (−3.02), 11-03 (−2.05), 11-06 (−1.92), 11-16 (−6.94); V_OR kept 10-30 (−3.02).
- **Splice period on its own** (SBX40 fires 08-24..11-23, n=8 resolved): all fires 12.5% / −3.56 / MAE −7.10. V_QC-suppressed 3 at −5.53; kept 5 at −2.38. Every RSI<40 fire in this drawdown lost; a veto that hits some of them looks good mechanically.

**Through Simon's rule:** V_QC is the closest thing to "follow the whales": it says don't buy the dip while money is leaving tech and junk credit at the same time. In 2018+ that mostly held. In 2010-17 the same flag fired 5 times and all 5 were winners. The test can't tell which era the next fire belongs to, and its 2018+ support was mostly written after the fact. Keep it as a logged flag on every STRONG_BUY. Don't let it block one.

**Live check** (signal_performance_log.csv exits through 12-22; event tracking_log through 12-22; flow_history close 12-23 732.86):
- **STRONG_BUY 20d n=23, 56.5%, +0.03 (unchanged since 12-15).** 10d n=25, 56.0%, +0.61. 5d n=26, 65.4%, +0.61. New results: 12-14 5d **+4.74%**, 12-07 10d +1.55%, 12-04 10d −0.23%. To the 12-23 close: 12-14 +5.08%, 12-16 +5.27%, 12-04 +0.66%, 12-07 +1.63%. The four December STRONG_BUYs are all in profit so far. None resolve 20d before 2027-01-05.
- BUY_WATCH 20d n=33, 63.6%, −0.18. HOLD 20d n=17, 35.3%, −0.93 (HOLD is still the worst-resolving label).
- **Contradictions to flag:** (1) Quick Action said "HOLD: WAIT FOR A DIP LOW" on 12-14 and 12-16, which so far are the two best fires of the drawdown (+5.1/+5.3%). That's one cluster, but it's the second time "wait" has cost money in this event (see P9 T2 note). (2) The 12-14/12-16 fires came at flow percentile ~5-6 and are winning, which is the counter-case to P12. (3) Both are RSI<40 and V_QC-off (only V_C was on), so they support PR #9 and say nothing against V_QC.
- Event 2026-11-05: UNRESOLVED; stabilization 6/6 since 12-21, the first 6/6 of the event. Drawdown tracker moved to BASING on 12-22. Ledger: H/I (RSI<30, 690.43) +5.57%, A/G −0.75%, B/C/F −3.20%, D/E −4.04%. Entries that waited for confirmation are still the worst in this event, 7 weeks in.

**Caveats:** day-level rows overlap. Splice composite is the live intraday value (one 1.0-point difference on the overlap). SBX40 has no GEX leg. Flow data starts 2007-04 for HYG/IEF, so there's no pre-2007 check. All vetoes were defined before this run; the bar was fixed before running. V_QC's design used the same Oct-Nov 2026 fires that now sit in the 2018+ sample.

## 2026-12-19 — P0g(b): does the cross-asset money-flow score add anything on top of curve caution / the deep-drop switch, and does it grade STRONG_BUY?

**VERDICT: inconclusive as a de-risk add-on and as a STRONG_BUY filter. No signal change, no PR.** One real finding, held as a hypothesis (new **P12**): when the flow score is in its top half (percentile ≥ 50), STRONG_BUY-type fires have had much shallower drawdowns at the same average return. P(MAE20 ≤ −5) was 0–5% vs 21–27% for fires with flows in the bottom half, in every proxy and both eras. That makes it a **risk grade** for a STRONG_BUY, not a return filter. It failed the pre-set filter bar on return in SB 2018+ by 0.04–0.08 pp, and the live data since 12-14 runs against it so far.

**Data and method** (`research/p0g_flow_overlap.py`; `p0g_flow_overlap_output.txt`, `p0g_flow_overlap_results.json`). Flow score = `research/money_flow/flow_study.compute` (8 pairs, trailing 2y z-scores, expanding percentile, no look-ahead), flow_history.csv 2010-02-09..2026-12-18, 4,236 days. Curve caution copies `quick_action.curve_read` (yield_curve.csv). The STRONG_BUY proxies are the same as P8(c)/P11, from deep_history_backtest_log.csv (2010..2026-08-21, closes, no GEX leg), with outcomes from flow_history so windows resolve. All three tests and their bars were fixed before running. Section C4 (threshold sweep + month bootstrap) was run after seeing section C.

**A. De-risk overlap: flow bottom 20% (F) vs curve caution (C).** The two flags are unrelated (corr −0.03; both on 3.3% of days 2010+).

| Era | cell | n | fwd20 | med120 | P(−10% in 120d) | MAE120 |
|---|---|---|---|---|---|---|
| 2010-17 | C&F / C only / F only / neither | 24 / 69 / 567 / 1324 | −0.55 / −0.04 / +0.97 / +1.08 | +2.41 / +3.48 / +5.55 / +6.73 | 25.0 / 20.3 / **23.5** / 11.5% | −6.09 / −5.18 / −6.22 / −3.79 |
| 2018+ | C&F / C only / F only / neither | 106 / 427 / 312 / 1287 | **+5.02** / +0.64 / +0.77 / +0.92 | +12.06 / +5.86 / +6.82 / +7.94 | 29.2 / 40.7 / **42.9** / 15.4% | −6.45 / −8.16 / −8.58 / −6.39 |

On days when curve caution is off, F still doubles to triples the chance of a 10%+ drop (2.04x in 2010-17, 2.79x in 2018+). So the information is real and separate from curve caution. As a sizing rule it doesn't clear the bar. Overlays (half exposure while on; CAGR / max DD):

| Rule | 2010+ | 2010-17 | 2018+ |
|---|---|---|---|
| always | 12.05 / −34.1 | 12.26 / −19.4 | 11.78 / −34.1 |
| C (live rule) | 11.95 / −27.7 | 12.57 / −19.4 | 11.37 / −27.7 |
| F | 11.07 / −24.1 | 10.59 / −12.4 | 11.41 / −24.1 |
| C or F | 11.23 / −22.7 | **10.80 / −12.4** | **11.57 / −22.7** |

2018+ passes (DD 5pp better than C, CAGR +0.2). 2010-17 fails on cost: −1.77 pp/yr for the DD gain. In that era C is on only 4.7% of days, so "C or F" is really just F. Same trade-off as FINDINGS.md (about 1 pt/yr). When both flags are on in 2018+, fwd20 is +5.02. That's the panic low, so "half size when both" would have been the worst cell to cut. **Not proposed.**

**B. Risk-on trigger vs the deep-drop switch** (ATH drawdowns ≥ 8% since 2010; descriptive, n is small). In the episodes where both fired:
- 2018-Q4: switch 10-29 → MAE60 −11.19, fwd120 +10.75. Risk-on 2019-01-09 (after the low) → MAE60 −0.22, fwd120 +14.91.
- 2020: switch 02-28 → MAE60 −24.75, fwd120 +13.83. Risk-on 04-14 → MAE60 −3.79, fwd120 +17.64.
- 2022: switch 04-29 → −11.2 / −11.31. Risk-on 05-31 (before the low) → −11.4 / −4.09. Both bad.
- 2025: switch 04-04 → −1.74 / **+30.98**. Risk-on 05-05 → −0.84 / +20.18. Here the switch was right and waiting cost 10.8 pp.

The risk-on trigger came after the low in 3 of 4 of these episodes (2022 the exception). It gave the better 120d result in 3 of 4 and less MAE60 in 3 of 4. That fits "don't be first", but it's 4 episodes. The 2015, 2018-Q1, 2020-09, 2024 and 2026-03 dips never triggered it: they were too short, so Buy 1 alone was right. The current drawdown (ATH 10-06, low 12-15 −11.6%) has no switch yet (first RSI<30 was 11-20, so the switch level is 655.3) and no risk-on trigger (percentile 7.8, 20d change −0.25 on 12-18).

**C. STRONG_BUY split by flow percentile** (hit / fwd20 / MAE20 / P(MAE20 ≤ −5)):

| Proxy | era | flow pct ≥ 50 | flow pct < 50 |
|---|---|---|---|
| SB (RSI<50, SKEW) | 2018+ | n=46 (15 mo) 69.6% / +1.44 / **−1.45 / 4.3%** | n=91 (19 mo) 70.3% / +1.52 / −3.09 / 27.5% |
| SB40 (PR #9) | 2018+ | n=15 (9 mo) 93.3% / +3.19 / **−0.32 / 0.0%** | n=37 (11 mo) 86.5% / +3.23 / −2.62 / 21.6% |
| SBX50 | 2010-17 | n=70 81.4% / +3.02 / −1.13 / 2.9% | n=262 69.5% / +1.67 / −2.83 / 21.0% |
| SBX50 | 2018+ | n=81 74.1% / +1.93 / −1.60 / 4.9% | n=253 62.8% / +0.83 / −3.56 / 27.3% |
| SBX40 | 2010-17 | n=33 87.9% / +2.71 / −1.37 / 0.0% | n=156 71.8% / +2.23 / −2.43 / 16.7% |
| SBX40 | 2018+ | n=29 86.2% / +3.00 / −0.66 / 0.0% | n=134 68.7% / +1.58 / −3.19 / 23.1% |

(SB 2010-17 has n ≤ 10, not usable.) The 20d score change (dscore ≥ 0) split was weaker and mixed on MAE in 2010-17.
- **Robustness (post-hoc, C4).** The MAE gap has the same sign at thresholds 40/50/60/70 in all six cuts. At 30 it reverses for SB 2018+. Month-block bootstrap of the MAE20 gap at 50: the 95% CI excludes zero in SB40 2018+ [+0.17, +4.06], SBX50 2010-17 [+0.42, +2.96], SBX50 2018+ [+0.55, +3.45] and SBX40 2018+ [+1.36, +3.96]. It includes zero in SB50 2018+ [−0.29, +3.95] and SBX40 2010-17 [−0.38, +2.43]. The fwd20 gap includes zero everywhere.
- **Why it isn't a filter.** It would drop about two-thirds of fires (SB 2018+: 91 of 137) that returned the same on average. The bar needed better fwd20 AND MAE20 in SBX 2010-17, SBX 2018+ and SB 2018+, and SB 2018+ fwd20 is −0.08 (SB50) / −0.04 (SB40).
- **Failure cases** (SBX40 2010+, fwd20 ≤ −5, first per month): 2011-07-27 (pct 4.7), 2015-08-28 (8.5), 2018-11-21 (3.2), 2022-04-14 (16.3), 2022-01-14/02-04 (~21), 2025-03-20 (37.2), 2010-06-02 (0.3), 2015-12-18 (40.7), 2010-05-04 (46.4). None was at pct ≥ 50. The bottom-band fires include 2018-11 and 2011-07, but also the best SB 2018+ fires (pct < 20: n=11, 90.9% / +2.47).

**Through Simon's rule:** this is the "whales" read. A dip-buy while money across assets is still moving toward risk has been a shallow dip. A dip-buy while money is hiding in bonds, gold and the dollar has paid the same on average, but about 1 in 4 went 5%+ against you first. That supports full size vs staged size. It doesn't support skipping the buy.

**Live check** (signal_performance_log.csv through 12-18 exits; event tracking_log through 12-18):
- **STRONG_BUY 20d n=23, 56.5%, +0.03.** Split by flow percentile on the fire date: **≥ 50: 10/10, +3.03** (June–July). **< 50: 3/13, −2.28** (the 3 winners were 09-14..16 at pct 27–38; all 10 Oct–Nov losers were at pct 12–28). 10d: ≥ 50 10/10 +3.66; < 20 0/5 −2.58. This is the P12 hypothesis in live form, but it's 2 regimes (summer bull vs fall drawdown), so treat it as 3–4 clusters, not 23 tests.
- **Counter-evidence starting now:** STRONG_BUYs on 12-14 (697.43, pct 5.9) and 12-16 (696.15, pct 5.2) are both deep "defensive-flow" fires. To the 12-18 close they're +4.3% / +4.5%. 12-07 (pct 8.4) is 5d −3.04; 12-04 (pct 11.3) is 10d −0.23. If 12-14/12-16 resolve 20d positive, the live split weakens.
- BUY_WATCH 20d n=33, 63.6%, −0.18 (pct ≥ 50 81.8% / +1.48 vs pct 20–50 57.9% / −0.64).
- Regime 12-17/12-18 HOLD (composite 1.5 → 3.9; GEX +10.2B on triple witching). Quick Action still "HOLD: WAIT FOR A DIP LOW" and flow "RISK-OFF FLOWS" at percentile 7.8, even though SPY is +5.6% off the 12-15 low. That's the confirmation lag Simon accepts: the risk-on trigger needs the score up 0.5 in 20d, and it's at −0.25.
- Event 2026-11-05: UNRESOLVED 2/6 escalation, 5/6 stabilization. Ledger H/I (RSI<30, 690.43) +5.32%; A/G −0.99%; confirmation entries B/C/F −3.43%, D/E −4.27%. Early entries still beat confirmation entries in this event.
- **Contradiction to flag:** none against a live rule. PR #9 (RSI<40) is still contradicted live (see 12-16 entry). The two new RSI<40 STRONG_BUYs (12-14 RSI 34.65, 12-16 38.81) are both up so far, which is the first live support for it.

**Caveats:** day-level rows overlap. Flow-score history starts 2010, so there's no pre-2010 check. Deep proxies stop 2026-08-21, so the Oct–Dec 2026 fires are only in the live table. "Pct ≥ 50" was one of three pre-set bins; the 40/60/70 sweep and the bootstrap were done after seeing the results. Episode counts in section B are 4.

**P0g remaining:** (a) daily log vs backtest, (c) BTC/oil pairs, (d) TQQQ sizing. (b) done here.

## 2026-12-16 — P11: which RSI should gate STRONG_BUY, simple-average or Wilder?

**VERDICT: REJECTED (switching the gate to Wilder). Keep the simple-average RSI. No signal change, no PR.** The two RSIs do disagree often, but at the same firing frequency Wilder isn't a better gate: in the live-like proxy since 2018 it was worse on hit rate, return and drawdown. Raw Wilder < 40 looks better on return, but that is mostly a stricter cut, not a better definition. Both readings' edge sits on the days they **agree**. That is a hypothesis (P11b), not a rule, because the live-like proxy and the live record don't support it.

**Data and method** (`research/p11_rsi_definition.py`; `p11_rsi_definition_output.txt`, `p11_rsi_definition_results.json`):
- Same proxies, forward windows and eras as P8(c): deep_history_backtest_log.csv 1995-10..2026-08-21, closes only, no GEX leg. **SB** = composite ≥ 1, VIX > 17, SKEW > 138. **SBX** = the same without SKEW. First 100 days dropped for Wilder warm-up, so pre-2010 counts differ slightly from P8(c).
- Fixed before running: Wilder is less spread out (std 11.2 vs 15.9), so "< 40" is not the same cut. I tested raw 40/50 and **frequency-matched** thresholds (SMA 40 = Wilder 43.9, SMA 50 = Wilder 51.0), matched on RSI only, never on returns. Bar to switch: Wilder at least as good on fwd20 AND MAE20 in all SBX eras and SB 2018+, and no worse within episodes.

**1. How different they are (7,662 days).** Correlation 0.886, median gap 5.2 points, ≥ 15 points on 6.0% of days. The simple average moved *against* that day's price on 24.7% of days (Wilder 0%), because an old day leaves the 14-day window. Below 40: SMA 18.9% of days, Wilder 11.3%.

**2. Gate results** (hit / fwd20 / MAE20 / P(MAE20 ≤ −5)):

| Set | base | SMA < 50 (live) | SMA < 40 (PR #9) | Wilder < 43.9 (matched) | Wilder < 40 (raw) |
|---|---|---|---|---|---|
| SB 2018+ | 67.2% / +1.06 / −2.69 / 18.1% | n=133, 69.2% / +1.42 / −2.61 / 20.3% | **n=51, 88.2% / +3.18 / −2.03 / 15.7%** | n=49, 77.6% / +2.69 / −2.59 / 26.5% | n=15, 86.7% / +4.83 / −2.62 / 20.0% |
| SBX 2018+ | same | n=331, 65.3% / +1.07 / −3.11 / 22.1% | n=162, 71.6% / +1.81 / −2.77 / 19.1% | n=155, 67.7% / +1.71 / −3.09 / 23.9% | n=81, 69.1% / +2.19 / −2.72 / 17.3% |
| SBX 2010–17 | 67.3% / +0.97 / −2.05 / 12.1% | n=345, 72.8% / +1.99 / −2.47 / 16.8% | n=199, 75.9% / +2.38 / −2.23 / 13.1% | n=208, 76.0% / +2.48 / −2.33 / 15.4% | n=128, 84.4% / +3.21 / −1.73 / 9.4% |
| SBX pre-2010 | 59.1% / +0.44 / −3.23 / 22.2% | n=474, 64.1% / +0.72 / −3.09 / 23.8% | n=207, 67.6% / +1.48 / −2.75 / 22.7% | n=230, 70.9% / +1.44 / −2.57 / 17.0% | n=128, 71.1% / +1.77 / −2.36 / 16.4% |

Fires per year, SB 2018+: 15.4 (SMA < 50), 5.9 (SMA < 40), 5.7 (matched Wilder), 1.7 (raw Wilder < 40). SB 2010–17 has n=10 or fewer and isn't usable.

- **Matched Wilder fails the bar** in SB 2018+ and SBX 2018+, on both sides.
- **Raw Wilder < 40** beats SMA < 40 on both sides in all three SBX eras, but fails on drawdown in SB 2018+, with only 15 days in 5 episodes. It also reaches far fewer episodes (SBX 2018+: 13 of 39, vs 23). An SMA cut with the same frequency (< 35.1, post-hoc) gives similar numbers: SBX 2018+ +2.39 / −2.38 and 2010–17 +3.49 / −1.59 are slightly better than Wilder, pre-2010 +1.29 / −2.97 is worse. So the gain comes from being stricter.

**3. Episode level (upside missed vs drawdown avoided).** The first fire under SMA < 40 and under matched Wilder is the same day in 13 of 15 SB 2018+ episodes and 14 of 21 SBX 2018+. Wilder minus SMA on the first fire, SBX: pre-2010 +0.30 [95% −0.36, +0.98], 2010–17 +0.39 [−0.03, +0.92], 2018+ −0.11 [−0.54, +0.24]. No measurable difference. Within episodes, matched Wilder days beat the other fires in 20/20 SBX 2018+ episodes (SMA 15/20) and 12/12 SB (SMA 10/12), but 16/19 vs 17/19 in 2010–17. Part of that is mechanical: Wilder tracks price more closely, so it picks the lower closes in an episode.

**4. When they disagree.** SBX, all eras: both low (SMA < 40 and Wilder < 43.9) n=452, 74.1% / +2.16 / MAE −2.41. SMA only n=116, 62.1% / +0.85 / −3.21. Wilder only n=141, 64.5% / +0.98 / −3.30. "Both" beat SMA < 40 alone on return and drawdown in all three SBX eras (+1.61 vs +1.48, +2.62 vs +2.38, +2.32 vs +1.81). Why it isn't wired in:
- In the live-like SB 2018+ proxy, the 11 days it would drop were **winners** (90.9%, +2.20, MAE −1.70), and drawdown doesn't improve (−2.12 vs −2.03).
- Episode bootstrap (post-hoc) of both minus SMA-only: pooled +1.30 [+0.10, +2.65], but every single era's interval includes zero (2018+ +2.02 [−0.99, +4.59]), and so does drawdown.
- Live disagrees too: both n=8, 37.5% / −0.56; SMA-only n=3, 66.7% / −0.04.

**5. Roll-off artifacts.** 57 of 296 crossings of the 40 line (19%) came on quiet days (SPY < 0.5%, Wilder moving < 3 points). When such a day switched the SMA gate ON, the result was n=34, 58.8%, +0.01, MAE −3.56, vs +1.31 / −2.83 for other switch-ons (n=120). But 2010–17 reverses (+2.45 vs +0.68), and it's 9–13 cases per era. Suggestive only.

**Failure cases.** SMA < 40: 2022-04-20 (SMA 37, Wilder 51: −11.9, the case "both" would have skipped), 2018-11-23 (−11.0), 2025-03-21 (−8.9, MAE −12.0). Matched Wilder: 2018-11-23 and 2025-03-21 again, 2022-04-22 (−8.5), 2022-02-11 (−5.3). Neither definition avoids the big failures.

**Through Simon's rule:** neither RSI shows where the whales are moving. Both only say how far price has fallen. Changing the RSI formula doesn't add confirmation.

**Caveats:** day-level rows overlap. No GEX leg in the deep proxy. SB is effectively 2015+. Section 8 of the output (SMA 35.1 match, "both" neighbours, bootstrap, roll-off by era) was run after seeing the first results. The deep log stops 2026-08-21, so the Oct–Dec 2026 losers are only in the live replay.

**Display fix: proposed, NOT done.** The dashboard still shows two unlabelled RSIs (12-11: 57.3 vs 36.8). Proposal: Quick Action's RSI row says "RSI(14, Wilder)" and adds the gate's simple-average value when the gap is ≥ 10 points; the RSI tile and chart legend say "simple avg". The session's privacy plugin refused the command that wrote this change because it named a file holding the account email, so I left it. No code or branch was pushed.

**Live check (signal_performance_log.csv, exits through 12-15; event tracking_log through 12-15; the 12-16 rows are a 2pm ET pull, so not scored):**
- **STRONG_BUY 20d n=23, 56.5%, +0.03, worst −6.41.** Two different records: 13/13 winners, +2.88 avg through September, then **0/10, −3.69 avg** for every fire from 10-16 to 11-16 (11-16 resolved −5.53). 10d n=23, 56.5%, +0.61. 5d n=25, 64.0%, +0.44 (12-04 −3.18, 12-07 −3.04).
- BUY_WATCH 20d n=32, 65.6%, −0.04, worst −10.05 (11-17 resolved −5.82). HOLD 20d n=14, 21.4%, −1.35.
- **Live still contradicts PR #9, and by more than before.** RSI < 40: n=11, 45.5%, −0.37. RSI 40–50: n=12, 66.7%, +0.39. On 11-28 it was +0.98 (n=7) vs +1.44 (n=10), so the live figures in the PR text are out of date. Both groups are negative since October; RSI depth didn't separate winners from losers in this drawdown. Weigh this before merging #9.
- **New STRONG_BUY 12-14** (698.40 pull, RSI 34.65 simple / 34.1 Wilder, so it fires under every version). The next close, 688.57, was a new low for the drawdown, under 689.81 from 11-20, and the regime fell to HOLD (composite 1.5 → −0.7). Quick Action said "HOLD: WAIT FOR A DIP LOW" on both days, so its dip filter handled this better than the raw label (n=1).
- A Wilder gate would also have fired on 12-11 (HOLD live, Wilder 36.8; 705.29, −2.37% to 12-15) and on 10-19 (−3.46% 20d). It would have helped nothing in this drawdown.
- P8e flags: V_QC, V_RC and V_OR were all OFF on 12-04, 12-07 and 12-14. Only credit (HYG/IEF 10d −1.11) was on, on 12-14. The whale-flow vetoes missed these three fires, which are −5.4%, −4.5% and −1.3% to the 12-15 close.
- Event 2026-11-05: ESCALATING 3/6, stabilization 1/6. Every ledger entry is now under water and at its worst: H/I −0.22%, A/G −6.20%, B/C/F −8.52%, D/E −9.31%. The RSI < 30 entry's zero-drawdown record ended 12-15.

## 2026-12-12 — P9: tier the stress flags by trigger (backwardation / regime = de-risk; credit / flow = no-adds only)

**VERDICT: REJECTED as proposed. No code change, no PR.** The proposed tiering puts the wrong triggers in the "de-risk" tier. T4 (regime DEFENSIVE/CRISIS) days have had the best forward returns of any stress flag since 2018 (fwd20 +4.08%, P(−10% in 60d) 5.2% vs 13.8% base), and going to cash on T4 cut 2018+ CAGR from 12.93% to 6.09% while max drawdown got *worse* (−34.1 → −35.9). The T1 level filter (count credit breaking only when HYG is below its 50d MA) also fails: 87% of T1 days are already below the 50d MA, and the few above it were the *worse* ones (20d 47.1% / −1.88%, n=34 days, 12 episodes, mostly 2007-09). **What the test does support is the rule already on main:** "no new adds while VIX is in backwardation 3+ days, add once contango is back" roughly halves drawdown for almost no return cost, in all three eras. Nothing to wire in; current quick_action.py (NO RUSH on any of T1-T4) stays as it is.

**Data and method** (`research/p9_defend_tiering.py`; output `research/p9_defend_tiering_output.txt`, `p9_defend_tiering_results.json`):
- flow_history.csv 2007-04-11..2026-12-11 (4,951 days); regime from deep_history_backtest_log.csv (ends 2026-08-21), so anything using T4 stops there. HYG and SPY are raw closes (no dividends), same as live.
- Triggers copy quick_action.py on main as of today, which already has the P0b 2-day persistence: **T1** HYG 5d ≤ −1.5% today and yesterday; **T2** VIX/VIX3M > 1 for ≥ 3 closes; **T3** flow red (HYG/IEF 10d ≤ −1% & def/cyc 10d ≥ +3%) today and yesterday; **T4** regime DEFENSIVE/CRISIS. "Alone" = no other trigger on. TIER1 = T2∪T4 (proposed de-risk). TIER2_only = T1∪T3 with neither T2 nor T4.
- Three tests, all fixed before running: (1) day-level fwd20/fwd60, MAE20, P(MAE20 ≤ −5), P(−10% within 60d); (2) "no adds" test per episode (runs ≤ 5d apart merged): buy at the start close vs the first close after it clears, common endpoint = clear + 20d; (3) cash or 50% trim overlays while a trigger is on (decided at close, applied next day, no costs, no cash yield).

**1. Day level (20d / 60d / drawdown):**

| Era | Set | days (eps) | fwd20 (hit) | fwd60 | MAE20 | P(MAE20 ≤ −5) | P(−10% in 60d) |
|---|---|---|---|---|---|---|---|
| 2007+ | base | 4951 | +0.76 (65.0%) | +2.29 | −2.72 | 17.8% | 15.0% |
| 2007+ | TIER1 (T2∪T4) | 542 (38) | +1.78 (66.2%) | +4.42 | −4.93 | 32.3% | 27.9% |
| 2007+ | TIER2_only (T1/T3 alone) | 261 (72) | +1.09 (62.5%) | +3.58 | −2.95 | 24.9% | 17.6% |
| 2007-09 | TIER1 | 226 (8) | −0.21 (59.3%) | −0.14 | −7.01 | 42.0% | 49.1% |
| 2007-09 | TIER2_only | 51 (12) | +1.07 (54.9%) | +0.78 | −3.43 | 33.3% | 23.5% |
| 2010-17 | TIER1 | 65 (11) | +2.61 (63.1%) | +5.94 | −3.15 | 33.8% | 6.2% |
| 2010-17 | TIER2_only | 120 (35) | +1.93 (68.3%) | +4.98 | −2.13 | 13.3% | 9.2% |
| 2018+ | base | 2249 | +0.98 (66.1%) | +3.08 | −2.66 | 17.8% | 13.8% |
| 2018+ | TIER1 | 251 (19) | **+3.35 (73.3%)** | +8.14 | −3.53 | 23.1% | 14.3% |
| 2018+ | TIER2_only | 90 (25) | **−0.04 (58.9%)** | +3.31 | −3.78 | 35.6% | 25.6% |
| 2018+ | T2 | 107 (13) | +4.35 (75.5%) | +12.08 | −4.89 | 30.4% | 28.4% |
| 2018+ | T3 | 111 (25) | −0.18 (55.6%) | +5.88 | −5.25 | 41.6% | 30.7% |
| 2018+ | T4 | 173 (10) | +4.08 (75.7%) | +7.92 | −2.50 | 19.7% | 5.2% |
| 2018+ | T1_alone | 23 (10) | −1.43 (47.8%) | +0.84 | −4.89 | 52.2% | 43.5% |

The tiers flip by era. In 2007-09 the T2/T4 days were the dangerous ones (49.1% chance of another −10% within 60d). Since 2018 it's the reverse: T2/T4 days are the panic itself and have bounced (fwd20 +3.35%), while credit/flow flags firing *without* backwardation came before more downside (fwd20 −0.04% vs +0.98% base, P(−10% in 60d) 25.6% vs 13.8%). With 25 episodes, about half from 2022, that is a hypothesis, not a rule.

**T1 level filter:** T1 below the 50d MA = 231 of 265 days, practically the same set as T1 (2007+ fwd20 +2.18 vs +1.66, P(−10% in 60d) 22.1% vs 25.3%). Above the 50d MA: 34 days, 47.1% / −1.88%, P(−10% in 60d) 47.1%. Most of those are 2007-10 and 2009-01, plus 2022-08-22; in 2010-17 n=3 days, in 2018+ n=7. So the filter would drop the riskier subset, the opposite of what was intended. Against the 200d MA, T1 *above* it looked benign (42 days, 85.7% / +4.33%, 0% P(MAE20 ≤ −5)), but there are 0 such days since 2018. Raw-price HYG drifts down over time, so "above its 200d MA" gets rarer. Not usable.

**2. "No adds until it clears" (episode level; end return early → late, MAE early → late):**

| Trigger | Era | eps | ret early → late | MAE early → late | P(MAE ≤ −10) early → late | late better |
|---|---|---|---|---|---|---|
| **T2** | 2007+ | 37 | +1.90 → +1.87 | **−5.42 → −2.71** | 18.9 → 8.1% | 29.7% |
| T2 | 2007-09 | 10 | −2.33 → −1.31 | −9.07 → −4.78 | 30.0 → 10.0% | 30.0% |
| T2 | 2010-17 | 12 | +3.75 → +3.46 | −2.31 → −1.40 | 8.3 → 0.0% | 25.0% |
| T2 | 2018+ | 15 | +3.25 → +2.73 | −5.49 → −2.38 | 20.0 → 13.3% | 33.3% |
| T4 | 2007+ | 17 | +5.32 → +3.89 (med +7.89 → +3.85) | −4.62 → −1.56 | 17.6 → 0.0% | 29.4% |
| T1 | 2018+ | 23 | +2.05 → +1.96 | −5.24 → −3.81 | 21.7 → 13.0% | 34.8% |
| T3 | 2018+ | 25 | +0.62 → +1.48 | −5.56 → −4.36 | 24.0 → 12.0% (but P(MAE ≤ −5) 32 → 40%) | 40.0% |
| TIER2_only | 2007+ | 85 | +1.59 → +1.28 | −3.09 → −2.78 | 7.1 → 4.7% | 37.6% |
| TIER2_only | 2018+ | 29 | +0.53 → +0.01 | −4.18 → −4.20 | 17.2 → 10.3% (P(MAE ≤ −5) 31 → 41%) | 31.0% |

- **T2 is the cleanest "don't be first" rule in the system.** Waiting for contango cuts average MAE in half in every era and costs 0.03pp on average 2007+ (+1.02 better in 2007-09, −0.29 in 2010-17, −0.52 in 2018+). The median late entry is +1.16% above the early one, so "a bit late" has a real cost, but it buys a lot less pain. That fits Simon's philosophy.
- T4 waiting also cuts MAE (−4.62 → −1.56), but it gives up the most (median 20d +7.89 → +3.85). In practice, a T4 day is usually also a buy-ladder day, and the ladder overrides NO RUSH in quick_action.
- T1/T3 without T2/T4: waiting barely helps (MAE −3.09 → −2.78 2007+, no help 2018+) and costs ~0.3–0.5pp. The 2018+ tail gets worse after they clear, because the drop often comes after the flag. As "no adds" flags they are weak, but also nearly free, and since 2018 their day-level fwd20 is below base. Keeping them as NO RUSH does no harm. Upgrading them to a trim isn't supported (next section).

**3. De-risk overlays** (CAGR B&H → rule, max DD B&H → rule):

| Rule | 2007+ | 2010-17 | 2018+ |
|---|---|---|---|
| T2 cash | 8.42 → 8.16, −56.5 → −47.3 | 11.32 → 10.75, −19.4 → −17.1 | 11.42 → 10.53, −34.1 → −25.4 |
| T2 trim 50% | 8.42 → **8.51**, −56.5 → −50.9 | 11.32 → 11.09, −19.4 → −15.7 | 11.42 → 11.16, −34.1 → −25.4 |
| T4 cash (to 08-21) | 9.03 → 5.82, −56.5 → −44.8 | 0 days | 12.93 → **6.09, −34.1 → −35.9** |
| T2∪T4 cash (proposed tier) | 9.03 → 6.90, −56.5 → −45.5 | 11.32 → 10.47 | 12.93 → 9.31, −34.1 → −28.2 |
| T1 cash | 8.42 → 5.66, −56.5 → −50.7 | 11.32 → 7.22, DD worse (−21.7) | 11.42 → 9.27, −34.1 → −22.9 |
| T3 trim 50% | 8.42 → 8.27, −56.5 → −53.7 | 11.32 → 10.46, DD −19.9 | 11.42 → 11.52, −34.1 → −26.3 |

A 50% trim on T2 is close to free (−0.23 to +0.09pp CAGR per era) and lowers max DD in every era. But each era's DD gain comes from one event: 2008-09-15, 2011-07-29 and 2020-02-26. In 31 T2 episodes, 20 had a positive fwd20. Simon's buy-low rule is "never exit into a drop", and the 2025-04-04 and 2026-03-30 T2 starts were followed by +11.5% / +12.6% in 20d. A trim rule built on 3 tail events isn't a validated setup, so I'm not proposing one. T4 as a de-risk tier is clearly wrong.

**Failure cases:** T2 starts that ran into much more downside: 2008-09-15 (fwd20 −15.60, MAE60 −37.17), 2009-02-03 (−14.34), 2011-07-29 (−8.78, MAE20 −13.20), 2018-12-10 (MAE20 −11.26), 2020-02-26 (−20.77, MAE −28.43), 2025-03-05 (MAE60 −14.85). T1/T3-alone early entries that failed: 2022-04-06 (−12.0), 2022-06-07 (−8.4, MAE −12.0), 2022-08-22 (−11.0), 2015-07-24 (−10.0), 2018-11-19 (−7.8, MAE −12.9), 2015-12-16 (−10.3).

**Live T2 (n=1):** backwardation run 11-17..11-25, T2 on 11-19 (715.87) through 11-25, contango 11-27 (728.32). Measured to 12-11 (705.29): early −1.48%, MAE −3.64% (11-20 low 689.81); late −3.16%, MAE −3.41% (12-10). Here waiting cost 1.7pp and saved almost nothing. One event, but it is the counter-case. 12-10 had a 1-day backwardation (VIX/VIX3M 1.015) that cleared 12-11, so T2 is not on.

**Caveats:** day-level rows overlap. Episode counts are small per era (T2 10/12/15). The overlay is a cash-switch upper bound, not what NO RUSH means. SPY is price-only. T4 is computed with gex=None and stops 2026-08-21, so the Nov-2026 DEFENSIVE day isn't in it. The 2018+ "TIER2_only is the dangerous one" result leans on 2022.

**Live check (signal_performance_log.csv through 12-11; event tracking_log through 12-11):**
- STRONG_BUY: 5d n=24, 66.7%, +0.59, worst −8.43 (11-13). 10d n=23, 56.5%, +0.61. **20d n=22, 59.1%, +0.28, worst −6.41.** Resolved since the last run: 11-10 20d −3.34, 11-13 20d −6.41. Every STRONG_BUY from 10-16 to 11-13 has now resolved 20d negative. The 12-04 STRONG_BUY (RSI 40.38) is 5d −3.18; it and 12-07 (RSI 42.72) would be BUY_WATCH under PR #9 (RSI<40). Consistent with P8(c).
- BUY_WATCH: 20d n=31, 67.7%, +0.15, worst −10.05; 11-12 BUY_WATCH 20d −7.18.
- Regime: 12-10 CAUTION (composite −2.4, 1-day backwardation, SPY 703.50, −10.07% from the high), 12-11 HOLD (composite 1.5). Event 2026-11-05: ESCALATING 3/6, stabilization 1/6. Ledger: H/I (RSI<30 / −10% from high, 690.43) +2.20%; A/G −3.91%; confirmation entries B/C/F −6.29%, D/E −7.10%. Waiting for confirmation is still the worst set of entries in this event.
- **Contradiction / data issue:** regime_log spy_rsi jumped 45.24 → **57.33** on 12-11 while SPY rose only +0.25%, and Quick Action shows RSI 36.8. I checked: 57.33 is the correct simple-average RSI14 from flow_history closes. The jump happens because the large 11-20 loss dropped out of the 14-day window. quick_action uses a different (Wilder-type) RSI. The STRONG_BUY RSI leg (<50 today, <40 in PR #9) reads the simple-average one, so on days like 12-11 the two RSIs disagree by ~20 points around the gate. New backlog item P11.

## 2026-12-09 — P10: DEFENSIVE on the first post-shock RSI<30 day

**VERDICT: inconclusive → no code change. Don't make DEFENSIVE block the buy, and don't override it either.** DEFENSIVE/CRISIS on the first post-shock RSI<30 close does mark a much rougher next month: MAE20 −8.36% vs −3.55%, P(MAE20 ≤ −5) 75% vs 31%, fwd20 −0.81% vs +2.43% (n=8 vs 13). The drawdown gap holds in all 4 definitions I tried. But the 60-day result is still positive (+4.56%, 75% hit), all of the extra risk comes from the 2001-02 and 2008-09 bear markets, and no waiting rule improves both return and drawdown. The 2018+ DEFENSIVE cases (2022-09-27, 2025-04-04, n=2) were both clean winners, and so was the live 11-20 case (+5.57% at 10d). Today's quick_action text for DEFENSIVE is "hold, but don't add in size yet", plus "a retest is likely" when the drawdown ladder is active. That fits the data, so it stays as it is. No PR.

**Data and method** (`research/p10_defensive_rsi30.py`; output `research/p10_defensive_rsi30_output*.txt`, `p10_defensive_rsi30_results*.json`):
- regime_signal comes from deep_history_backtest_log.csv (1995-10-17..2026-08-21). It is computed with gex=None, but DEFENSIVE/CRISIS doesn't use GEX: DEFENSIVE = composite ≤ −3 or HYG < 74, CRISIS = HYG < 68. SPY closes come from the deep log before 1999 and flow_history.csv from 1999 through 2026-12-09, so outcomes resolve. RSI14 is the simple-average version from deep_history_backtest.py.
- **Shock** = SPY close-to-close ≤ −3.5%. **Window** = 0–20 trading days after a shock. **S** = window days with RSI14 < 30. **DEF** = DEFENSIVE or CRISIS. **FIRST** = the first S day in each shock cluster (shocks ≤ 20d apart are chained), which gives event-level results without overlap. These were fixed before running. Robustness: shock ≤ −3.0% and ≤ −4.0%, and window 10 and 30 days.
- Outcomes: fwd5/20/60, hit, MAE20/MAE60 (worst close t+1..t+h vs the entry close). Wait rules from the FIRST day are measured to a common endpoint T+60, with cash if the rule never fires: **W1** first later non-DEF close, **W2** first close with RSI ≥ 40, **W3** first RSI < 30 close after RSI went back above 30 (the retest).

**1. Day level (main definition; overlapping windows):**

| Set | n | fwd20 (hit) | fwd60 (hit) | MAE20 | P(MAE20 ≤ −5) | MAE60 |
|---|---|---|---|---|---|---|
| all days | 7762 | +0.77 (63.7%) | +2.27 (69.3%) | −2.74 | 18.1% | −5.00 |
| all DEF days | 430 | +2.93 (70.7%) | +5.53 (74.9%) | −4.34 | 33.7% | −6.68 |
| RSI<30 outside shock window | 314 | +0.71 (57.6%) | +3.60 (71.0%) | −3.34 | 22.0% | −5.90 |
| S (window & RSI<30) | 104 | +3.97 (75.0%) | +9.34 (91.3%) | −4.93 | 41.3% | −6.31 |
| S & DEF | 54 | +7.08 (85.2%) | +12.00 (94.4%) | −3.91 | 42.6% | −5.39 |
| S & not DEF | 50 | +0.61 (64.0%) | +6.47 (88.0%) | −6.02 | 40.0% | −7.31 |

At the day level, DEFENSIVE post-shock RSI<30 days look like the best days to buy. That's misleading. The DEF days pile up deep inside bear-market clusters (2001-09 9/9 DEF, 2009-01 13/13, 2002-09 7/7), where the later, lower RSI<30 days did well. The non-DEF side is dragged down by 2020-02 (8 S days, composite +0.9, not flagged; MAE20 −22% avg).

**2. Event level, FIRST S day per cluster (the live 11-20 situation):**

| Definition | FIRST & DEF: n / fwd20 (hit) / fwd60 (hit) / MAE20 / P(MAE20 ≤ −5) | FIRST & not DEF: same |
|---|---|---|
| main (≤ −3.5%, 20d) | 8 / −0.81 (37.5%) / +4.56 (75.0%) / −8.36 / 75.0% | 13 / +2.43 (84.6%) / +6.07 (76.9%) / −3.55 / 30.8% |
| ≤ −3.0%, 20d | 7 / −1.54 (28.6%) / +4.16 (71.4%) / −8.64 / 85.7% | 21 / +1.90 (76.2%) / +5.68 (71.4%) / −3.74 / 42.9% |
| ≤ −3.5%, 10d | 11 / +0.74 (54.5%) / +7.31 (81.8%) / −7.19 / 63.6% | 12 / +2.62 (83.3%) / +5.82 (75.0%) / −3.69 / 33.3% |
| ≤ −4.0%, 20d | 7 / +2.43 (57.1%) / +9.69 (85.7%) / −5.59 / 57.1% | 7 / +1.53 (71.4%) / +6.45 (85.7%) / −4.83 / 42.9% |

DEF has the worse MAE20 in 4/4 definitions. On return it's mixed: DEF is worse at 20d in 3/4, and at 60d it is worse in 2/4 and better in 2/4.

**3. By era (main definition, FIRST):** pre-2010 DEF n=6: fwd20 −3.99 (16.7% hit), MAE20 −10.54, P(MAE20 ≤ −5) 100%, fwd60 +1.24; not DEF n=5: +2.38 / −1.80. 2010-17: no DEF first days (5 not DEF: +4.57, 100% hit, MAE20 −1.62). 2018+ DEF n=2 (2022-09-27 +5.93, 2025-04-04 +11.52; MAE20 −1.81) vs not DEF n=3 (−1.06, MAE20 −9.68, including 2020-02-27). After 2010 the sign reverses, but on 2–3 cases.

**4. Wait rules from the FIRST day (main definition, to T+60, policy vs entering at A):**

| | FIRST & DEF (n=8): Δret mean (med) / ΔMAE mean (med) | FIRST & not DEF (n=13) |
|---|---|---|
| W1 wait for DEF to clear | −3.07 (−3.38) / +2.92 (−1.10) | −1.42 (−1.35) / −0.84 (−1.00) |
| W2 wait for RSI ≥ 40 | −0.37 (−0.91) / +1.79 (+2.10) | −2.32 (−3.70) / −0.53 (−2.76) |
| W3 wait for the RSI<30 retest | −1.83 (+2.40) / +3.67 (+3.36) | −3.44 (−0.17) / +1.46 (+0.74) |

(ΔMAE > 0 = less drawdown.) Waiting for DEFENSIVE to clear is the worst choice: it costs 3% and the median case gets no drawdown help. Under DEF, the retest (W3) is the best drawdown buy: +2.4 return / +3.4 MAE in the median case. But its mean is negative because 2 of 8 never retested (2001-09 and 2025-04, the latter +22.8% missed). That's the "one buy now, second only on a real second leg" logic quick_action's ladder already uses, so nothing new to wire in. In the other definitions W3 under DEF also helps MAE (+3.0 to +4.8) with a mean return change of −0.4 to −3.3.

**Through Simon's rule.** A post-shock RSI<30 close is already "not first": the shock day has passed. Under DEFENSIVE, history says expect a retest more often than not (75% saw another −5%), but the 60d payoff was still positive in 6 of 8. So a measured first buy plus "no adds in size until the retest or the second leg" is what the data supports. Suppressing the buy entirely (W1) costs about 3% and doesn't protect the median case. Upgrading DEF days to "add" isn't supported either, since the day-level edge is a cluster artifact.

**Failure cases.** FIRST & DEF that lost: 2002-07-10 (fwd60 −10.65, MAE60 −13.2), 2008-10-08 (−4.78 / −22.6), 2009-01-23 (+2.35 but MAE60 −18.1), 2002-09-12 (MAE20 −12.7). FIRST & not DEF that lost (the regime missed): 2020-02-27 (composite +0.9, HOLD; MAE20 −25.1), 2022-04-29 (CAUTION; −2.66 / MAE60 −11.2), 1998-08-04 (CAUTION; MAE −10.3).

**Caveats:** 21 first-day events (8 DEF), 13 of them pre-2010, and only 2 DEF cases after 2010. The pre-2007 DEF label is composite-only (no HYG). HYG < 74 is a raw price level, so it isn't comparable across eras (it drove 21 of 54 S&DEF days, mostly 2009/2022). The deep-log composite isn't identical to the live one (no live flow legs). Closes only. 4 definitions × 3 wait rules were printed; only the result that held in every definition (DEF = more 20d drawdown) is treated as a finding.

**Live check (signal_performance_log.csv / summary through 12-09; gex_log 12-09; event tracking_log / DAILY_NOTES through 12-08):**
- **11-20 itself:** first S day (d+0, −3.62% shock, RSI 29.36, composite −3.1 DEFENSIVE). DEFENSIVE 5d +5.34%, 10d +5.57% (n=1). It resolved like the 2018+ DEF analogs, not the pre-2010 ones. The H/I ledger entries (690.43) are +4.99% at 12-08 with zero drawdown, still the best rules in the event.
- STRONG_BUY: 5d n=23, 69.6% hit, +0.75, worst −8.43; 10d n=23, 56.5%, +0.61, worst −6.12; **20d n=21, 61.9%, +0.60, worst −6.22**. The 11-10 fire resolved 20d at −3.34% on 12-08, so 8/8 STRONG_BUYs from 10-16 to 11-10 resolved 20d negative. BUY_WATCH 20d n=30, 70.0%, +0.39, worst −10.05.
- New STRONG_BUYs on 12-04 (728.86, RSI 40.38) and 12-07 (720.28, RSI 42.72, composite 1.5). Under PR #9 (RSI < 40) both would have been BUY_WATCH. At the 12-09 pull (723.47) they're −0.74% and +0.44%. regime_signal has been BUY_WATCH since 12-08 (GEX −9.7, composite 1.5).
- Event (past its window): UNRESOLVED on 12-08, SPY −1.30% vs trigger, no new low since 11-20. Nothing in the live data contradicts a current rule. The 11-20 DEFENSIVE day was a winner, but it was a single case and matches the 2018+ history.

## 2026-12-05 — P7: 2-day GEX confirmation before GREEN

**VERDICT: INCONCLUSIVE as a signal rule (live-only, n=16 flips); wording fix opened as PR #10 (`claude/pr-gex-flip-wording`, text only).** Requiring a second positive-GEX day does separate the flips that turn into a dip from the ones that don't, at the 10-day horizon, in both halves of the live sample. But even the confirmed flips are below base at 20 days, and GEX history starts 2026-03-30, so there is no era check. The firmer finding is the other half of the question: **a first GEX flip positive is not an all-clear for loading.** In the live data it is a below-base moment on every measure, and the Nov-5 event's "first GEX > 0" entry was the worst rule in the ledger. The dashboard and the intelligence brief said the opposite ("that's the technical all-clear for loading"), so PR #10 rewords those two strings. No change to `compute_signal()`.

**Data and method** (`research/p7_gex_flip_confirm.py`; output `research/p7_gex_flip_confirm_output.txt`, `p7_gex_flip_confirm_results.json`):
- gex_log.csv SPY net_gex_b / VIX, 2026-03-30..2026-12-04 (170 days that match a flow_history.csv trading day). Outcomes use flow_history.csv SPY closes (through 12-04): fwd5/10/20, dip3/10d = worst close t+1..t+10 ≤ −3%, MAE10/MAE20.
- **Flip** = first GEX > 0 day after ≥ K consecutive GEX ≤ 0 days, K ∈ {1, 2, **3**, 5} (3 = the backlog's pre-registered value). **Held** = day 2 also GEX > 0. **GREEN rule** = GEX > 0 and VIX < 19, as `compute_signal()` defines it. The logged `signal` text was not used: until 2026-11-19 regime_analyzer mapped regime HOLD to "GREEN Hold - pos GEX, vol controlled" whatever GEX was, so that label is contaminated in the log.
- The no-look-ahead comparison measures held vs failed flips **from the day-2 close**, i.e. the day the 2-day rule would decide. Measuring from the flip close would give failed flips their own day-2 drop and flatter the rule (dip3 50% vs 0%).

**1. Base rates (day level; overlapping windows):**

| Set | n | dip3/10d | fwd10 | fwd20 (hit) | MAE10 | MAE20 |
|---|---|---|---|---|---|---|
| all live days | 170 | 16.9% | +0.51 | +0.92 (58.0%) | −1.52 | −2.07 |
| GEX ≤ 0 days | 103 | 16.7% | +0.81 | +1.23 (67.8%) | −1.54 | −1.99 |
| GEX > 0 days | 67 | 17.2% | +0.06 | +0.49 (44.4%) | −1.50 | −2.18 |
| GREEN rule days | 61 | 18.3% | −0.25 | −0.03 (40.7%) | −1.64 | −2.37 |
| GREEN on 1st positive day | 25 | 20.0% | −0.33 | −0.07 (45.8%) | −1.84 | −2.69 |
| GREEN on 2nd+ positive day | 36 | 17.1% | −0.19 | 0.00 (37.1%) | −1.51 | −2.15 |

In this window positive GEX was the *worse* time to own SPY, which is the GEX system's own premise (buy negative GEX). GREEN is a hold label, not an add signal.

**2. Flips from the flip close (K ≥ 3, n=16):** dip3/10d **26.7%** (4/15) vs 16.9% base, fwd10 −0.13, fwd20 +0.06 (42.9% hit), MAE10 −2.10, MAE20 −2.78. K ≥ 1: 19.2% / +0.28; K ≥ 2: 21.1% / +0.52; K ≥ 5: 22.2% / +0.27. GEX was negative again within 5 sessions after 86.7% of K ≥ 3 flips (88.5% K ≥ 1, 77.8% K ≥ 5): the sign of GEX is noisy day to day. Backlog's "3/15" is now 4/15 with 11-11 added.

**3. The 2-day rule, no look-ahead (from the day-2 close):**

| | n | dip3/10d | fwd5 | fwd10 | fwd20 | MAE10 | MAE20 |
|---|---|---|---|---|---|---|---|
| K≥3 held (GREEN confirmed) | 8 | **0.0%** (n10=7) | +0.35 | **+1.00** | −0.01 | **−0.99** | −2.00 |
| K≥3 failed (no GREEN under 2-day rule) | 8 | **25.0%** | −0.87 | **−0.92** | −0.51 | **−3.30** | −3.88 |
| K≥1 held | 16 | 6.7% | +0.07 | +0.13 | +0.18 | −1.32 | −2.27 |
| K≥1 failed | 11 | 18.2% | −0.38 | −0.32 | +0.25 | −2.68 | −3.31 |

**By period (K ≥ 3, fwd10 from the day-2 close):** Apr–Sep (bull run): held +1.78 (n=5) vs failed +0.08 (n=5). Oct–Nov (drawdown): held −0.95 (n=2) vs failed −2.59 (n=3). The split holds in both halves (~1.6–1.7 pp at 10d). At 20d it narrows to 0.5 pp and both groups are below base.

**4. Upside missed by waiting (both sides):** on the 8 flips that held, the day-2 close was +0.67% above the flip close (median +0.62). To a common t+20 endpoint (n=7): flip-close entry +0.96% / MAE −1.08 vs day-2 entry +0.32% / MAE −1.71. So for the flips that held, waiting a day cost on both sides. The rule's value is only in not calling the 8 failed flips GREEN, and the failed flips' damage mostly came after day 2 (MAE10 −3.30 from the day-2 close), so the 2-day rule would have avoided it.

**Failure cases.** 2-day rule still showed GREEN before a loss: 10-05 (flip 10-02, day-2 entry to t+20 −2.47) and 10-21 (flip 10-20, −5.26). It correctly withheld GREEN on 10-27 (from day-2 close MAE20 −10.68), 11-04 (MAE20 −5.89) and 11-11 (MAE10 −8.89). It withheld GREEN on two flips that then rallied: 07-21 (+2.99 fwd10) and 09-11 (+2.26 fwd20). Event 11-05 final report: entry D "first GEX > 0" (11-11, 759.62) was the worst rule (−9.11% worst, −4.05% at the window end); 11-11 was a failed flip.

**Caveats:** 8 months, one bull run and one drawdown, 16 flips (8 vs 8). Overlapping day-level windows. GEX is the 6 pm pull snapshot, outcomes use closes. No deep history exists for GEX, so no era check is possible and this stays a hypothesis. 4 K values × 2 measurement points were printed; K ≥ 3 was pre-registered, and the K ≥ 1 split points the same way.

**Next:** re-run `research/p7_gex_flip_confirm.py` in ~3 months. Pass bar for wiring a 2-day GREEN into `compute_signal()`: ≥ 25 K ≥ 3 flips, failed-flip dip3/10d at least 2x held, in both a rising and a falling stretch.

**Live check (signal_performance_log.csv through 12-04; event tracking_log / FINAL_REPORT through 12-04):**
- STRONG_BUY: 5d n=23, 69.6% hit, +0.75%, worst −8.43; 10d n=23, 56.5%, +0.61, worst −6.12; 20d n=20, 65.0%, +0.79, worst −6.22. The 11-06 fire resolved 20d at −0.89% on 12-04. Every STRONG_BUY from 10-16 to 11-06 has resolved 20d negative (−0.89 to −6.22, n=7). BUY_WATCH 20d n=30, 70.0%, +0.39, worst −10.05; 10d n=33, 63.6%, +0.07.
- **New STRONG_BUY on 12-04** (728.86, composite 2.5, GEX −11.5, RSI 40.38, VIX 21.67). Under PR #9 (RSI < 40) it would be BUY_WATCH (RSI 40.38 is 0.38 above the line). V_QC off (QQQ/SPY 10d −0.25, HYG/IEF 10d −0.30), V_RC off (SMH/SPY 10d −3.15). Logged for P8 / P8e follow-up.
- Live GEX flip 11-30 (GEX +0.29, VIX 21.96, so not GREEN) held on 12-01 (+3.6) and 12-02 (+0.59), then turned negative 12-03 and −11.5 on 12-04. SPY 732.92 → 728.08 (−0.66%) since the flip. Consistent with §2 (86.7% revert within 5 sessions).
- Event 2026-11-05 window closed 12-04 **UNRESOLVED**: SPY 728.08, −0.9% vs the trigger. Ledger ranking H = I (+5.57%, 0 DD) > A = G (−0.75%) > B/C/F (−3.21%) > D/E (first GEX > 0 / above zero gamma, −4.05%, worst −9.11%). The fast "all clear" rules were the worst add rules: consistent with P5, P8(c) and this entry. Nothing in the live data contradicts a current rule.

## 2026-12-02 — P6: QQQ lagging SPY (10d) as an early heads-up

**VERDICT: REJECTED as a heads-up, a wait rule, or a STRONG_BUY veto. No PR.** The live "≈2.5x base rate" reproduces (2.4x in 2026), but in 27 years of history the flag is mostly coincident with an SPY selloff (QQQ has beta > 1, so it lags whenever SPY falls), is *below* base in 2010–17, and in the case it was meant for (QQQ lagging while SPY is flat/up near its high) it does not raise first-episode dip odds and comes with *higher* forward returns. Waiting for QQQ to stop lagging costs return without cutting drawdown. As a veto on STRONG_BUY proxies the suppressed fires are bad on average only because of the 2008 and 2022 bear markets; at the cluster level most suppressed fires were winners. The one live split it makes (Jul-2026 winners vs Oct-2026 losers) comes from adding a credit leg, which is a P8e question, not a QQQ one.

**Data and method** (`research/p6_qqq_lag.py`; output `research/p6_qqq_lag_output.txt`, `p6_qqq_lag_results.json`):
- flow_history.csv SPY/QQQ closes 1999-03-10..2026-12-01 (6,946 days with fwd20). Flag **L_T** = 10d % change of QQQ/SPY ≤ T, T ∈ {−1.5, **−2**, −2.5, **−3**, −4}; −2 and −3 are the backlog's pre-registered values. Context split: **calm** = SPY 10d ≥ 0 (QQQ lags while the index holds: the heads-up case), **near** = calm and SPY within 3% of its 60d closing high, **falling** = SPY 10d < 0.
- Outcomes on SPY: P(close ≥ 3% below entry within 10d), P(≥ 5% within 20d), fwd10/20/60, hit20, MAE20 (worst close t+1..t+20). Episode = first fire after > 10 trading days without one. Eras 1999–2009 / 2010–17 / 2018+.
- Signal tie-in: deep_history_backtest_log.csv proxies as in P8 (SBX = composite ≥ 1 & VIX > 17 & RSI14 < 50; SBX40 = RSI < 40; SB/SB40 add SKEW > 138, effectively 2015+). Kept vs suppressed fires if L_−2 vetoed them.

**1. Day level, L ≤ −2 (P(dip ≥ 3% in 10d) / fwd20 / fwd60 / MAE20):**

| Context | 1999–2009 | 2010–17 | 2018+ | context base 2018+ |
|---|---|---|---|---|
| any (n=549 / 83 / 202) | 40.8% / −1.30 / −2.42 / −4.98 | **9.6%** / +1.59 / +4.72 / −1.73 | 29.7% / +0.85 / +4.09 / −3.22 | 21.1% / +1.00 / +3.11 / −2.69 |
| calm (143 / 44 / 51) | 35.7% / −0.31 / −0.49 / −3.92 | 11.4% / +1.04 / +4.41 / −1.84 | 27.5% / **+2.30** (74.5% hit) / +5.21 / −2.45 | 16.4% / +0.83 / +2.49 / −2.37 |
| near (64 / 38 / 38) | 15.6% / −0.40 / +0.78 / −3.37 | 10.5% / +0.71 / +4.32 / −1.74 | 28.9% / +1.34 / +4.44 / −2.78 | 13.2% / +0.54 / +1.84 / −2.24 |
| falling (406 / 39 / 151) | 42.6% / −1.65 / −3.10 / −5.35 | 7.7% / +2.22 / +5.07 / −1.61 | 30.5% / +0.37 / +3.71 / −3.48 | – |

Base: all 22.3% / +0.61 / +1.81 / −2.80; 1999–2009 28.3% / +0.02; 2010–17 15.6% / +0.97; 2018+ 21.1% / +1.00. 596 of the 834 L ≤ −2 days (71%) are "falling" days, i.e. coincident. In 2018+ every context has above-base dip odds *and* at-or-above-base forward returns: it is a chop/volatility flag, not a direction flag. Thresholds behave the same way (L ≤ −3 calm 2018+: 27.8% dip, fwd20 +3.24, n=18; L ≤ −4 2018+: fwd20 +2.58, n=23).

**2. Episode level (first fire, gap > 10d):**

| | all | 1999–2009 | 2010–17 | 2018+ |
|---|---|---|---|---|
| L ≤ −2 near: n / P(dip3/10d) / fwd20 (med) / MAE20 | 43 / **11.6%** / +0.44 (+0.76) / −2.22 | 20 / 5.0% / +0.59 / −1.86 | 10 / 10.0% / −0.07 / −2.07 | 13 / 23.1% / +0.62 / −2.87 |
| L ≤ −2 calm | 79 / 30.4% / +0.46 (+0.79) / −3.27 | 46 / 37.0% / −0.17 | 15 / 13.3% / +1.13 | 18 / 27.8% / +1.51 |
| L ≤ −3 calm | 39 / 43.6% / −0.28 (+1.04) / −4.21 | 24 / 58.3% / −1.33 | 6 / 16.7% / −0.90 | 9 / 22.2% / +2.95 |

Near-high base for dip3/10d is 13.9% (all), 17.9% / 10.9% / 13.2% by era. The near-high first fire, the actual "early heads-up" use, is at or below base in two of three eras. 2018+ is 23.1% on n=13.

**3. "Wait until QQQ/SPY 10d > −1" vs buying the flag close** (calm episodes, both held to t+60; n=78, median wait 6d): return −0.76 median (+0.14 mean, carried by 1999–2009), MAE −0.10 median (+0.66 mean). 2010–17: −0.68 / −0.01. 2018+: −0.52 / +0.43 mean, −0.86 / −0.06 median. Costs return in the median event and buys no drawdown protection. Not "confirmation".

**4. As a veto on STRONG_BUY proxies (kept vs suppressed fwd20 / hit / MAE20):**

| Proxy | 1999–2009 | 2010–17 | 2018+ |
|---|---|---|---|
| SBX | +0.42 vs −1.04 (n=260/74) | +1.99 vs **+2.16** (333/12) | +1.34 vs +0.25 (249/82) |
| SBX40 | +0.70 vs −0.03 (116/33) | +2.40 vs +2.07, MAE −2.27 vs **−1.39** (190/9) | +2.49 / 78.0% vs −0.01 / 54.5% (118/44) |
| SB40 (live-like) | – | no suppressed | +3.19 / 90.5% / −2.18 vs **+3.13 / 77.8% / −1.31** (42/9) |

On the live-like SKEW-gated proxy the veto removes fires that were as good as the kept ones with less drawdown. The SBX/SBX40 gap is concentrated in bear markets: SBX40 suppressed fires 2018+ by month were winners in 12 of 18 months (2018-03/04/10, 2019-05/06, 2020-09, 2021-02/03/09/10, 2024-09, 2026-07, at +1.7 to +7.7) and losers in 6 (2018-11 −10.08, 2022-01 −1.69, 2022-02 −3.23, 2022-04 −9.44, 2025-02 −3.07, 2026-02 −1.27). The mean is 2022-04 and 2018-11.

**5. QQQ lag + credit selling (V_QC = QQQ/SPY10 ≤ −2 AND HYG/IEF10 ≤ −1)**, tried because it is what separated the live clusters (below). SBX40 kept vs suppressed: 2007–09 −0.58 vs −1.76 (72/19), **2010–17 +2.36 vs +3.29 (194/5), reverses**, 2018+ +2.04 vs −1.03 (150/12). SB40: 2 suppressed days in all history (2025-02, 2026-02). By cluster: 8 winners (2007-11, 2011-03, 2011-06, 2018-04, 2018-10, 2019-05, 2019-06, 2022-01 +0.15) vs 7 losers (2008-01, 2008-07, 2008-09 −10.57, 2018-11 −10.08, 2022-02, 2025-02, 2026-02). Same era flip as P8's V_C. Not wired; folded into P8e.

**Failure cases.** Flag worked (near-high first fire, then a real drop): 2011-10-27 (fwd20 −9.55), 2012-10-09 (−4.27), 2022-01-05 (−4.65, MAE20 −7.93), 2024-07-17 (−2.37, MAE20 −7.10), 2026-10-14 (−1.27, MAE20 −4.76). False alarms in strong tapes: 2016-11-10 (+4.42), 2020-07-23 (+4.74), 2020-11-10 (+3.62), 2021-03-12 (+4.46). The 2020–21 "rotation out of growth" alarms are the reason the calm 2018+ forward return is above base.

**Caveats:** closes only. QQQ/SPY is a raw ratio, not beta-adjusted; a beta-adjusted residual was not tested (the falling/calm split is the cheap control). Day-level rows overlap, so episode tables are the honest ones. 2010–17 has few fires (44 calm days, 15 episodes). The veto tables use the P8 proxies without the live GEX leg. 5 thresholds × 4 contexts × 3 eras were printed; the verdict rests on the pre-registered −2/−3 and on results that held across contexts, not on any single cell.

**Live check (signal_performance_log.csv through 11-24 resolutions; event tracking_log through 12-01; flow_history through 12-01):**
- **The live 2.5x claim reproduces:** 2026 L ≤ −2 days had a 33.3% chance of a ≥ 3% dip in 10d vs 14.0% for all live days (n=30 days, but only two clusters: Jul 6–29 and Oct 14–Nov 12). In the calm context it is 14.3% vs 9.8% (n=7). Two clusters cannot overrule 27 years.
- **Live STRONG_BUY 20d split by the flag:** QQQ lag ≤ −2 on the fire day, 10 resolved, avg +0.17% (median +1.0, worst −6.22); no lag, 9 resolved, +1.67%. But the lag fires split cleanly by cluster: Jul 23–29 (5) all won (+3.0 to +5.0), Oct 16–Nov 3 (5) all lost (−1.0 to −6.2), which is the historical pattern (2021 wins, 2022 losses). HYG/IEF 10d was −0.34 to +0.27 in July and −1.47 to −1.97 on 10-16/10-22/10-26/11-02, so V_QC would have suppressed exactly the four Oct/Nov losers with credit selling (11-03, HYG/IEF −0.80, lost −2.16 and was not caught). BUY_WATCH 20d with lag: 5 resolved, avg −2.56 (incl. 10-23 −10.05) vs +1.00 without (n=24).
- Overall live: STRONG_BUY 20d n=19, 68.4% hit, +0.88%, worst −6.22 (5d n=23 69.6% / +0.75; 10d n=23 56.5% / +0.61). BUY_WATCH 20d n=29, 69.0%, +0.39%, worst −10.05. The 11-10 / 11-13 / 11-16 STRONG_BUYs resolved 10d at −4.24 / −3.54 / −0.64.
- Event 2026-11-05 (day 18, 12-01): **STABILIZING** 4/6, escalation 0/6. SPY 738.34 at the pull (+0.54% vs trigger, −5.52% from high), VIX 19.26 in contango, GEX +3.6B, above zero gamma and the 200MA. regime_signal HOLD (composite +2.7, below the STRONG_BUY gate at RSI 46). Ledger: H/I (RSI < 30 / −10% from high, 690.43) **+6.94% with 0 drawdown**, A/G +0.54% (MAE −5.99), B/C/F −1.95% (MAE −8.31), D/E −2.80% (MAE −9.11). Every "normalization" entry is still the worst; the deepest, most oversold entry is still the best. Consistent with P5 and P8(c); nothing in the live data contradicts a current rule. QQQ/SPY 10d is back to +0.66 (12-02), so no lag flag is on.

## 2026-11-28 — P8: STRONG_BUY re-fire veto / whale-flow veto / RSI<40 / invalidation

**VERDICT: P8(c) PASS — ready for review. P8(a) REJECTED. P8(b) rejected / untestable. P8(d) inconclusive.** Tightening the STRONG_BUY RSI leg from < 50 to < 40 is the only one of the four refinements that improves both sides in every era and every cut. RSI 40–50 fires drop to BUY_WATCH automatically, because the BUY_WATCH branch (composite ≥ 0, GEX < −5, RSI < 57) already covers them. It is the only refinement in this test that fits Simon's rule: the first RSI < 40 fire comes later and deeper in the dip than the current first fire, and it was the better entry on both return and drawdown in every era. The known cost: about 45% of 2018+ episodes (13/29) never get to RSI < 40, so they never become STRONG_BUY. Those were good shallow dips (+1.67% at 20d, 77% hit). They would still show BUY_WATCH. **The live record contradicts it on return** (see Live check), so the PR is labelled as a backtest-led change. PR #9: `claude/pr-strongbuy-rsi40`.

**Data and method** (`research/p8_refire_veto.py`, `research/p8c_rsi40_robustness.py`; outputs `*_output.txt`, `*_results.json`):
- deep_history_backtest_log.csv 1995-10-17..2026-08-21, closes only, simple-average RSI14 (the same formula as gex_tracker.py's live `spy_rsi_14`). **SB** = composite ≥ 1 & RSI < 50 & SKEW > 138 & VIX > 17 (P1/P2/P3 proxy, no GEX leg; 143 fire days / 35 episodes, effectively 2015+). **SBX** = same without SKEW (1,152 days / 114 episodes, 1996+) for the by-era check. Episode = fires separated by ≤ 10 trading days. Flow from flow_history.csv (SMH/RSP 2003+, HYG/IEF 2007+).
- Every variant was scored on the fires it keeps AND the fires it suppresses (upside missed vs drawdown avoided): fwd20, fwd60, MAE20 (worst close in 20d), P(MAE20 ≤ −3/−5). Base = all days.

**1. Headline table (day level; kept vs suppressed fires):**

| Variant | Set | 2018+ kept | 2018+ suppressed | 2010–17 kept / supp | pre-2010 kept / supp |
|---|---|---|---|---|---|
| current rule | SB | n=133, 69.2%, +1.42, MAE −2.61 | – | n=10, +0.30 | – |
| (a) re-fire-below veto | SB | n=83, 57.8%, +0.06, MAE −3.10 | **n=50, 88.0%, +3.66, MAE −1.80** | no fires suppressed | – |
| (a) | SBX | n=149, 61.1%, +0.38 | n=182, 68.7%, +1.63 | +1.57 / +2.24 | +0.21 / +1.11 |
| (b) V_OR (SMH/SPY10 ≤ −6 or def/cyc10 ≥ +3) | SB | n=82, 69.5%, +1.83, MAE −3.06 | n=51, 68.6%, +0.76, MAE −1.90 | +2.27 / −2.65 (n=6/4) | – |
| (b) V_OR | SBX | n=185, +1.55, MAE −3.15 | n=146, +0.46, MAE −3.06 | +2.03 / +1.86 | +1.02 / −0.33 |
| (b) V_C (HYG/IEF10 ≤ −1) | SB | n=104, 73.1%, +1.66 | n=29, 55.2%, +0.55 | −1.17 / +0.67 (n=2/8) | – |
| (b) V_C | SBX | +0.82 | +1.54 | +1.86 / +2.07 | +1.23 / −1.04 |
| **(c) RSI < 40** | SB | **n=51, 88.2%, +3.18, MAE −2.03, P(MAE≤−3) 31.4%** | n=82, 57.3%, +0.32, MAE −2.97, 34.1% | +1.20 / −1.05 (n=6/4) | – |
| **(c) RSI < 40** | SBX | **n=162, 71.6%, +1.81, MAE −2.77** | n=169, 59.2%, +0.36, MAE −3.44 | **+2.38 / +1.46**, MAE −2.23 / −2.80 | **+1.48 / +0.14**, MAE −2.74 / −3.34 |
| (d) invalidation | SB | nothing suppressed in 2018+ | – | +1.35 / −3.90 (n=8/2) | – |
| (d) | SBX | n=263, +1.40, MAE −2.65 | n=68, 50.0%, −0.22, MAE −4.90 | +1.87 / **+2.34** | +0.79 / +0.42 |

Base 2018+: 67.2%, +1.06, MAE −2.69. Base 2010–17: +0.97, MAE −2.05. Base pre-2010: +0.49, MAE −3.17.

**2. Why (a) is rejected.** The backlog hypothesis was that re-fires below the first-fire price, in a hot cluster, are the bad ones. In history they are the **best** fires. SB 2018+: 88.0% hit, +3.66%, MAE −1.80. The kept fires are near zero (+0.06). The same holds for SBX in every era. Buying lower within a working dip is what made the proxy money. The live Nov-2026 re-fires below 761.68 are the exception so far, not the rule. Combining (a) and (d) is just as bad (SB kept +0.18 vs suppressed +3.37).

**3. Why (b) is rejected or untestable.**
- **V_R and V_RC** (the rotation-shakeout veto P0 suggested) fire on 1 and 0 SB days in all of history. They cannot be tested. Live, they caught the 10-16/10-22/10-26 fires (resolved 20d avg −4.19%, n=3). This stays a live hypothesis.
- **V_C** (credit selling alone) flips sign by era: it suppresses better-than-kept fires in SBX 2010–17 and 2018+.
- **V_OR** lowers average return in every era, but the suppressed fires have *less* drawdown in SB 2018+ (MAE −1.90 vs −3.06), and in 2010–17 they are above base. Layered on top of RSI < 40, it helps in SBX 2018+ (kept +3.02 vs suppressed +0.66) and pre-2010 (+1.90 vs +0.57) but reverses in 2010–17 (+2.22 vs +2.78). Era-unstable, so not wired. Noted as P8e.

**4. (d) invalidation is inconclusive.** On the live-like SB proxy it suppresses only 2 days in history (2016-01, both losses). On SBX it helps clearly in 2018+ (suppressed 50.0% hit, −0.22, MAE −4.90, P(MAE ≤ −5) 35.3%), but in 2010–17 the suppressed fires beat the kept ones (+2.34 vs +1.87). Pre-2010 is mildly in favour. The P3 finding ("don't average down a failed STRONG_BUY") holds in 2018+ only. Keep as a caution in the text, not a rule.

**5. (c) RSI < 40 robustness** (`p8c_rsi40_robustness_output.txt`):
- **Within the same episode**, RSI < 40 days beat RSI 40–50 days on fwd20 in SB 2018+ 10/11 episodes (+2.02 vs +0.15, MAE −2.30 vs −3.31). For SBX: 2018+ 18/22, 2010–17 18/22, pre-2010 22/26. This is the strongest evidence, because it compares fires from the same market episode.
- **"Wait for RSI < 40" as a later entry.** In episodes that reach it, the first RSI < 40 fire beats the current first fire in every era. SB 2018+: +2.35 / MAE −1.50 vs +1.52 / −2.00 (n=16). SBX 2018+: +1.67 / −2.45 vs +0.28 / −3.45 (n=25). SBX 2010–17: +0.80 / −3.14 vs +0.03 / −3.58 (n=26). SBX pre-2010: +0.72 / −2.53 vs +0.20 / −2.78 (n=28). This is the "not first" half of Simon's rule, measured.
- **Upside cost ("not last" side).** Episodes that never reach RSI < 40 lose their STRONG_BUY. SB 2018+: 13/29 episodes, first-fire +1.67%, 77% hit, MAE −2.01. SBX: 9–13 episodes per era, +2.5 to +4.1%, 85–89% hit, shallow MAE. These were good, shallow dips, so this cost is real. Under the change they show BUY_WATCH ("setup building, scale in"), not nothing. Fire count falls 62% (SB 2018+ 133 → 51 days). Suppressed fires held 14% of the summed 20d points (26.2 of 188.4).
- **Threshold neighbours.** SB 2018+ improves monotonically: <35 +4.68 / 95.8%, <40 +3.18, <45 +2.10, <50 +1.42. SBX 2018+ and pre-2010 also improve monotonically. SBX 2010–17 is not monotonic: [35,40) +0.81 is worse than [45,50) +1.88, though <40 still beats 40–50 overall (+2.38 vs +1.46). 40 is the backlog's pre-registered value. I did not pick it from this table.
- **fwd60 is weaker.** SBX 2018+ RSI < 40 +3.46 vs 40–50 +3.86. SB 2018+ +6.50 vs +4.75. The edge is a 20-day edge. Past 60 days, most dip entries converge.
- **By year (SB, 40–50 vs < 40 fwd20):** 2021 +1.76 vs +3.86. 2025 −1.13 vs −0.31. 2026 (through Aug) −0.24 vs +4.30. 2022 had 2 fires at 40–50, −8.07, and none < 40. RSI < 40 was not better in every year: 2020 was a near-tie (+4.72 vs +5.03, n=2/1).

**Failure cases for RSI < 40 (still fired, still lost):** 2025-02/03 (SB < 40 fires averaged −0.31% 20d, MAE −3.40), 2015-12 / 2016-01 slow grinds. Live: 10-26 (RSI 38.1, −5.35%) and 10-30 (34.3, −3.66%) would still have been STRONG_BUY. **RSI < 40 would not have avoided the Oct-2026 cluster, only delayed it by 6 sessions** (761.68 → 762.64).

**Caveats:** the deep proxy has no GEX leg (live STRONG_BUY also needs GEX < −10). SB is effectively 2015+ (SKEW), and 2010–17 SB has n=10 days. Day-level rows overlap, which is why episode-level comparisons are shown. Closes only. 4 variants plus sub-variants were tested; (c) passes on consistency across eras and within episodes, not on one big number. The deep log ends 2026-08-21, so the Oct–Nov 2026 cluster is only in the live replay.

**Live check (signal_performance_log.csv through 11-27; event tracking_log through 11-27):**
- STRONG_BUY 20d now n=17, 76.5% hit, +1.25%, worst −6.22. 10-30 resolved at −3.66% (11-27). 10d n=22, 59.1%, +0.66. BUY_WATCH 20d n=29, 69.0%, +0.39, worst −10.05.
- **RSI < 40 on live STRONG_BUYs contradicts the backtest on return.** Kept (RSI < 40): 7 resolved, avg20 +0.98% (5/7 hits). Demoted (RSI 40–50): 10 resolved, avg20 +1.44% (8/10). The demoted bull-run fires (Jun–Sep) all won. The two demoted losers were 10-16 (−1.01) and 10-22 (−6.22). Open fires to date: RSI < 40 11-02/11-03/11-06/11-16 at −3.3/−3.6/−1.1/−1.6; RSI ≥ 40 11-10/11-13 at −3.0/−3.5. One bull run plus one drawdown: hypothesis-grade, but it is the reason the PR says "backtest-led".
- (a) on live: would have suppressed 10 fires (4 resolved, avg20 +2.30) vs kept +0.92. Live agrees with the rejection.
- V_RC / V_C on live: suppressed 10-16/10-22/10-26 (−4.19 avg, n=3). This is the one place live disagrees with "untestable/rejected". Still a hypothesis (P8e).
- Event 2026-11-05 (day 16, 11-27): SPY 727.33 (−0.96% vs trigger), contango restored, VIX 23.81, credit holding, status UNRESOLVED (2/6). Ledger: H/I (RSI < 30 / −10% from high, 690.43) +5.34% with 0 drawdown. B/C/F (753.01) −3.41%. D/E (759.62) −4.25%. regime_signal HOLD, composite back to +1.5. The best live entry so far was the deepest, most oversold one, consistent with (c)'s direction.

## 2026-11-25 — P5: early vs confirmation entries after SPY ≤ −3.5% one-day drops

**VERDICT: inconclusive, no new entry rule.** In a typical shock the trigger-day close is as good as or better than every confirmation entry. The confirmation rules' better *average* numbers come almost entirely from the two crash events (2008-09-15 and 2020-02-27). In those, the confirmation never fired or fired weeks later, so the rule sat in cash. Take those two out and every confirmation rule costs return, and most don't cut drawdown much either. Two specific results: **"first contango" is not confirmation.** It fires a median 2.5 days after the trigger, costs about 1%, and in the median event gives no drawdown protection. **"Credit holding" (HYG 5d ≥ 0) is worse than the trigger close on both sides.** The only waiting rule that held up on drawdown in every definition was "first close with RSI14 < 30 at or after the trigger". Its return edge changes sign across definitions, so I'm not wiring it in. No PR.

**Data and method** (`research/p5_confirmation_entries.py`; output `research/p5_confirmation_entries_output*.txt`, `p5_confirmation_entries_results*.json`):
- SPY/VIX from deep_history_backtest_log.csv for 1995–98 and flow_history.csv for 1999-01-04..2026-11-25 (identical unadjusted closes where they meet). VIX3M from 2006-07, HYG from 2007-04. Closes only.
- Event = SPY close-to-close ≤ −3.5%, first of a cluster (≥ 20 trading days since the previous qualifying drop). 23 resolved events 1997-10..2025-04, plus 2026-11-05 still open. Robustness checks: (i) the README definition (≥ 20d since the previous *event*, which splits 2008/2020 into several events): 28 resolved; (ii) a −3.0% threshold: 38 resolved.
- Rules fixed before looking, mirroring the live entry ledger. **A** trigger close · **G5/H10** −5%/−10% vs the 60d closing high before the drop · **I** RSI14 < 30 (simple-average RSI, as in deep_history_backtest.py) · **B** first contango (VIX/VIX3M < 1) · **C** VIX < 22 · **C2** VIX ≤ 0.8 × trigger-day VIX · **K** HYG 5d ≥ 0 · **F** stabilization proxy (contango AND VIX < 22 AND HYG 5d ≥ 0) · **R** close back above the pre-drop close. VIX9D < VIX has no deep history and is not tested. A rule has 60 trading days to fire. The common endpoint is T+60. "Policy vs A" treats an event where the rule never fired as cash (0 return, 0 MAE). MAE = worst close from the rule's entry to T+60.
- Base (all days 1995+): fwd60 +2.26%, hit 69.2%, MAE60 −5.01%, P(MAE60 ≤ −5) 35.0%.

**1. Main definition, 23 resolved events:**

| Rule | avail / fired | Lag med | Cost vs A avg | To T+60 avg (med) | Hit | MAE avg | P(MAE ≤ −5) | Policy vs A: Δret / ΔMAE (mean) | Δret / ΔMAE (median) | Mean ex-2008/2020: Δret / ΔMAE |
|---|---|---|---|---|---|---|---|---|---|---|
| A trigger | 23/23 | 0 | 0 | +4.16 (+6.93) | 73.9% | −7.78 | 56.5% | – | – | – |
| I RSI<30 | 23/22 | 0 | −1.50 | +5.27 (+6.92) | 77.3% | −6.52 | 45.5% | +0.88 / +1.54 | 0 / 0 | +0.14 / +0.99 |
| B contango | 15/14 | 2.5 | +1.08 | +4.88 (+5.09) | 78.6% | −5.20 | 42.9% | +0.63 / +3.85 | −1.02 / −0.53 | −1.62 / −0.30 |
| C VIX<22 | 23/13 | 29 | +5.00 | +2.32 (+1.38) | 61.5% | −2.08 | 15.4% | −2.85 / +6.60 | −4.34 / +6.07 | −4.36 / +4.27 |
| C2 VIX −20% | 23/20 | 8.5 | +3.60 | +2.92 (+2.28) | 75.0% | −4.40 | 25.0% | −1.62 / +3.95 | −2.21 / +1.78 | −3.05 / +1.55 |
| K credit holding | 14/14 | 5 | +2.09 | +1.53 (+3.19) | 57.1% | −10.14 | 57.1% | −2.01 / −0.92 | −2.53 / −2.35 | −1.88 / −0.72 |
| F stabilized | 14/7 | 29 | +4.15 | +3.10 (+3.27) | 71.4% | −0.44 | 0.0% | −1.99 / +9.00 | −2.00 / +6.84 | −4.50 / +5.31 |
| R reclaim pre-drop | 23/20 | 15.5 | +5.36 | +0.65 (+1.87) | 60.0% | −6.50 | 40.0% | −3.59 / +2.13 | −4.87 / −0.14 | −4.91 / +0.74 |
| H10 −10% from high | 23/17 | 0 | −0.30 | +2.64 (+3.87) | 76.5% | −9.51 | 70.6% | −2.20 / +0.75 | 0 / 0 | −2.41 / +0.82 |

(ΔMAE > 0 = less drawdown than A.)

**2. By era (policy vs A, mean Δret / ΔMAE):**

| Rule | pre-2010 (12) | 2010–17 (5) | 2018+ (6) |
|---|---|---|---|
| I RSI<30 | +0.69 / +0.89 | +1.62 / +1.79 | +0.64 / +2.62 |
| B contango | +4.48 / +7.88 (n=4) | −1.25 / −0.34 | −0.37 / +4.67 |
| C VIX<22 | −2.41 / +7.12 | −3.59 / +2.91 | −3.11 / +8.65 |
| F stabilized | +2.11 / +17.1 (n=3) | −3.03 / +4.62 | −3.17 / +8.59 |
| K credit | −3.76 / −3.06 (n=3) | −1.49 / +0.18 | −1.57 / −0.78 |
| R reclaim | −2.51 / +3.18 | −5.02 / +1.53 | −4.57 / +0.52 |

**3. Robustness (policy vs A, mean Δret / ΔMAE):**

| Rule | main (23) | README def (28) | −3.0% (38) | 2018+ README def (8) | 2018+ −3.0% (11) |
|---|---|---|---|---|---|
| I RSI<30 | +0.88 / +1.54 | +0.50 / +1.94 | −0.99 / +1.95 | −1.96 / +2.14 | +1.47 / +2.48 |
| B contango | +0.63 / +3.85 | −0.70 / +4.08 | −0.31 / +1.84 | −2.22 / +3.37 | +0.10 / +3.36 |
| C VIX<22 | −2.85 / +6.60 | −4.01 / +6.62 | −2.41 / +4.71 | −6.27 / +6.05 | −2.11 / +6.13 |
| F stabilized | −1.99 / +9.00 | −3.94 / +8.39 | −0.98 / +7.56 | −6.32 / +6.00 | −2.27 / +5.97 |
| K credit | −2.01 / −0.92 | −2.31 / +0.03 | −1.10 / +0.20 | −2.73 / −0.45 | −0.84 / −0.05 |

**Reading it through Simon's rule ("not first, not last"):**
- **Waiting a few days for the term structure to normalize (B) buys nothing in a normal shock.** Median paired result: −1.02% return, −0.53 pp *more* drawdown. Its positive mean comes from 2008-09 (never fired, so it sat in cash through −37%) and 2020-02 (fired on day 40, 4.9% below the trigger). Outside those two crashes it is worse on both sides (−1.62 / −0.30).
- **Real confirmation (VIX < 22, or F = contango + VIX < 22 + credit holding) does buy drawdown protection,** about +6 to +9 pp less MAE. When F fires, MAE averaged −0.44% and P(MAE ≤ −5) was 0% (n=7). But it fires in only about half the events, a median 29 days late, and costs 2–4.5% of return per event (median −2.0, ex-crash mean −4.5). That is insurance against the roughly 1-in-10 crash, not a better entry. It is "late," and under Simon's rule late is acceptable. Its cost is now measured, though: about 2% median per event.
- **Credit holding (K) is rejected as an add trigger.** It fires day 3–5, often at a dead-cat bounce, and the drawdown after is *worse* than A (−10.14 vs −7.78 avg MAE). 2008-09 K fired on day 5 and lost 26%.
- **Reclaiming the pre-drop close (R) is the worst rule:** −3.6 to −5.2% per event, and it doesn't consistently protect (median ΔMAE −0.14).
- **Near highs vs already falling.** Near-high shocks (< 2% off the 60d high, n=6): A hit 100%, +9.31% to T+60, MAE −2.06. Every waiting rule was worse on return (−1.1 to −9.3). Already-falling shocks (n=17): A +2.34%, MAE −9.80, P(MAE ≤ −5) 70.6%. That is where confirmation earns its keep (F ΔMAE +11.88 at −0.06 return, n=10 available / 4 fired; B +1.49 / +5.85).

**Failure cases:** for early entry (A): 2008-09-15 (−25.5% to T+60, MAE −37.2), 2002-07-10 (−10.7 / −13.2), 2020-02-27 (−0.7 / −25.1), 2022-04-29 (−2.7 / −11.2), 2009-01-20 (+7.4 but MAE −15.5), 1998-08-04 (−0.2 / −10.3). For confirmation entries: 2020-06-11 (C/F filled 12.4–12.7% above the trigger; missed +14%), 2009-04-20 (C never fired; missed +11.8%), 1997-10-27 (C filled +10.5% higher and ended −0.4), 2022-04-29 (C2/K/R bought a bounce and lost 6.5% / MAE −14.7).

**Caveats:** 23 events (5 in 2010–17, 6 in 2018+). Means are dominated by 2 crash events, which is why medians and ex-crash numbers are shown. Closes only. No GEX, VIX9D or flow legs. RSI is the simple 14-day version from deep_history_backtest.py, not necessarily the live one. 10 rules × 3 definitions = many comparisons. Only drawdown-side results that held in every cut are treated as findings.

**Live check (signal_performance_log.csv through 11-24; event tracking_log through 11-24; gex_log 11-25):**
- SPY 716.94 on 11-25 (−2.38% vs the 734.40 trigger). regime_signal HOLD 11-23..11-25 (composite −0.9), after DEFENSIVE on 11-20. VIX 28.08, still in backwardation. Event ESCALATING (4/6 on 11-24).
- **P5 rules on the live event:** contango, VIX < 22 and F all fired on day 2 (11-09) at 753.01 and are −4.8% to date (MAE −8.3%). That is the deep-history B pattern: an early "normalization" is not confirmation. **I (RSI < 30) fired 11-20 at 690.43, +3.84% to date**, and A is −2.38%. This event was a near-high shock (−1.58% off the high), the group where history says A wins. So far it is behaving like the already-falling group. One event.
- **Contradiction:** regime_signal was **DEFENSIVE on 11-20**, the same close where the best-performing ledger entry (RSI < 30) fired. P0b already found DEFENSIVE is a "no new adds" flag rather than a sell. P5 says a first RSI < 30 close after a shock historically beats the trigger close on drawdown in every era. Added as P10.
- Resolved STRONG_BUY (all live): 5d n=23, 69.6% hit, +0.75%, worst −8.43%. 10d n=21, 61.9%, +0.86%, worst −6.12%. 20d n=16, 81.2%, +1.56%, worst −6.22%. The 10-22 and 10-26 20d windows resolved at −6.22% and −5.35%. Every STRONG_BUY since 10-16 (entries 735.40–763.86) is −2.5% to −6.1% to date. BUY_WATCH 20d n=29, 69.0%, +0.39%, worst −10.05% (10-23). P8 (re-fire veto / invalidation) remains the most relevant open item for the live failure.

## 2026-11-21 — P3: second tranche after a STRONG_BUY-type entry falls further (and/or downgrades)

**VERDICT: inconclusive. No second-tranche rule.** A small add on a shallow dip (−2% within 5 days of a first fire) is fine but no better than adding on any −2% dip after 2010. Deeper adds are worse. A −5% break within 20 days of a first fire is a **below-base** place to add in all three eras (n=19 episodes). A downgraded breach (composite < 1) is worse than an ordinary breach in 2018+. That points toward a "don't average down a failed STRONG_BUY" caution, not a buy rule. It goes to P8 for testing as a veto. Not wired in; no PR.

**Data and method** (`research/p3_second_tranche.py`; output `research/p3_second_tranche_output.txt`, `p3_second_tranche_results.json`):
- deep_history_backtest_log.csv 1995-10-17..2026-08-21, closes only. **SB** = STRONG_BUY proxy (composite ≥ 1 & RSI14 < 50 & SKEW > 138 & VIX > 17, as P1/P2), 35 first-fire episodes, 2015-09..2026-07 (34 with a full 30d window). **SBX** = same without SKEW, 114 episodes 1996..2026, used for the by-era check. Episode = first fire with > 10 trading days since the previous fire. **First fires only**; P2's breach numbers mixed in re-fire days.
- Tranche trigger: first close ≤ P0·(1−x%) within W days (x/W = 2/5, 3/10, 5/20), in three forms: any; `dg` = composite < 1 that day (signal downgraded); `on` = proxy still firing (re-fire below entry). The tranche must have ≥ 5 days left. Common exit T = first fire + 30 (also 20).
- 2-unit budget: **ALL** = 2 units at the first fire. **ONE** = 1 unit, the other idle. **TR** = 1 unit + 1 unit at the trigger if it fires. **STAG** = 1 unit + 1 unit on day 5 regardless (time-split control). Portfolio MAE = worst mark-to-market, % of budget. **Base** = the same TR mechanics starting from every day (day level).

**1. Return of the second tranche itself (tranche close → T30), SBX first fires vs base (any day):**

| Trigger | Era | SBX fired / eps | Hit | Avg (med) | Further MAE | P(further ≤ −3) | Base hit / avg / further MAE |
|---|---|---|---|---|---|---|---|
| −2% in 5d | full | 25 / 113 (22.1%) | 80.0% | +3.25 (+4.88) | −2.21 | 24.0% | 67.0% / +1.96 / −4.19 |
| −2% in 5d | pre-2010 | 6 / 41 | 100% | +5.86 | −0.06 | 0% | 63.0% / +1.49 / −4.61 |
| −2% in 5d | 2010–17 | 8 / 35 | 62.5% | +2.13 | −3.95 | 50.0% | 73.9% / +2.43 / −3.14 |
| −2% in 5d | 2018+ | 11 / 37 | 81.8% | +2.65 | −2.11 | 18.2% | 70.8% / +2.63 / −4.02 |
| −3% in 10d | full | 24 / 113 | 62.5% | +2.25 (+2.93) | −2.88 | 33.3% | 66.7% / +1.94 / −4.25 |
| −3% in 10d | 2018+ | 9 / 37 | 44.4% | −0.41 | −3.70 | 44.4% | 70.9% / +2.51 / −4.25 |
| −5% in 20d | full | 19 / 113 (16.8%) | 52.6% | +0.55 (+0.44) | −3.25 | 42.1% | 63.4% / +1.66 / −4.20 |
| −5% in 20d | pre-2010 | 5 / 41 | 40.0% | +0.42 | −3.02 | 40.0% | 60.0% / +1.03 / −4.69 |
| −5% in 20d | 2010–17 | 7 / 35 | 57.1% | +1.94 | −2.93 | 42.9% | 69.3% / +3.19 / −2.29 |
| −5% in 20d | 2018+ | 7 / 37 | 57.1% | −0.73 | −3.73 | 42.9% | 66.6% / +1.93 / −4.44 |
| −3% in 10d, downgraded | 2018+ | 6 / 37 | 33.3% | −1.17 | −4.40 | 50.0% | 71.6% / +2.98 / −5.01 |

- The shallow add beats base on the full sample, but after 2010 it is roughly base on return (2010–17 +2.13 vs +2.43; 2018+ +2.65 vs +2.63). The full-sample edge comes from 6 pre-2010 episodes. The 2018+ further-MAE is better than base (−2.11 vs −4.02); 2010–17 is worse (−3.95 vs −3.14).
- Tranche returns fall as the trigger deepens: +3.25 → +2.25 → +0.55 (full). Base barely moves: +1.96 → +1.94 → +1.66. **At −5% within 20d the tranche is below base in every era** (pre-2010 +0.42 vs +1.03, 2010–17 +1.94 vs +3.19, 2018+ −0.73 vs +1.93). A STRONG_BUY-type entry that is −5% down within a month is usually a failed call in a grind (2022, 2025-02, 2018-10, 2011-07, 2008-08), not a deeper bargain.
- The downgrade split (`dg`) is era-dependent: worse than the plain breach in 2018+ (−1.17 vs −0.41 at −3%/10d), better in 2010–17 (+4.93, n=4) and pre-2010 (+3.45, n=4). n = 4–6 per cell.

**2. The live-like proxy (SB, with SKEW, 2010+) is worse on every trigger:** −2%/5d n=7, hit 57.1%, avg −0.95 (med +0.50), further MAE −4.10. −3%/10d n=7, 42.9%, −0.61, −5.32. −5%/20d n=6, 33.3%, −0.85, −5.47. −3%/10d downgraded n=4, 25.0%, −2.50, −8.02. With H=20: −2%/5d n=7, +0.56 avg. Compare P2's "+2.50% from the breach (14 episodes)". That number included re-fire days. **On first fires only, the SB second tranche does not pay.** n=7 is too small to call, but it does not support a tranche rule. Fired episodes (−2%/5d, tranche date, tranche→T30, further MAE): 2015-12-15 (12-18, −3.15, −7.18), 2016-01-04 (01-07, −0.60, −5.77), 2018-03-19 (03-22, +0.50, −2.35), 2020-09-18 (09-23, +1.21, +0.27), 2021-05-05 (05-12, +4.08, +1.20), 2021-09-13 (09-20, +4.96, −1.24), 2025-02-21 (02-27, −13.63, −13.63).

**3. Whole position on a 2-unit budget (H30, −2%/5d trigger):**

| Set | ALL avg / MAE / P(MAE ≤ −3) | TR | STAG (day-5 split) | ONE | Per unit deployed: TR vs ALL |
|---|---|---|---|---|---|
| SBX full (113) | +1.60 / −3.14 / 38.1% | +1.16 / −1.84 / 21.2% | +1.29 / −3.11 | +0.80 / −1.57 | +1.90 vs +1.60 |
| SBX 2018+ (37) | +1.29 / −3.24 / 37.8% | +1.04 / −1.98 / 27.0% | +0.96 / −3.22 | +0.64 / −1.62 | +1.60 vs +1.29 |
| SB 2018+ (28) | +1.64 / −2.57 / 21.4% | +0.77 / −1.59 / 17.9% | +1.22 / −2.66 | +0.82 / −1.29 | +1.31 vs +1.64 |

- All-in at the first fire has the highest total return in every set. TR's lower drawdown comes mostly from leaving half the money in cash: vs ONE, the add earns +0.36 for 0.27 pp more MAE (SBX full). A plain time split (STAG) does worse than ALL on return with the same drawdown, so splitting by time does not help. If you split at all, make the second half conditional on a shallow dip. But on the SB proxy even that loses to all-in (+0.77 vs +1.64 in 2018+).

**Failure cases (where averaging down hurt most):** 2025-02-21 (first fire −15.78 to T; −2% tranche 02-27 −13.63; −5% tranche 03-10 −9.86), 2022-04-11 (−10.46; −3% tranche −7.55), 1998-07-23 (−13.68; tranche −7.89), 2011-07-26 (−9.78; tranche −6.99, further MAE −13.20), 2008-08-19 (−5% tranche on 2008-09-15, −3.36, further −7.25), 2022-01-05, 2015-12-09. Each is a slow grind or a regime break, not a one-day shock.

**Caveats:** episode n is small (SB 34, SBX 113, with 4–25 tranche fires per cell). Closes only. No GEX leg, and the deep proxy is not the live signal (it has no flow-red override). The deep log ends 2026-08-21, so the current event is not in the backtest. Ten trigger variants were tested; I'm treating the one cross-era-consistent result (−5%/20d below base) as a hypothesis, not a rule.

**Live check (signal_performance_log.csv through 11-20; event tracking_log through 11-20):**
- SPY 690.43 on 11-20 (−11.65% from the 781.50 high; −5.99% vs the 11-05 trigger). regime_signal went BUY_WATCH (11-17/18) → HOLD (11-19) → **DEFENSIVE** (11-20, composite −3.1), the first DEFENSIVE in live history. Event status ESCALATING 4/6. Ledger: early A/G −5.99%, confirmation B/C/F −8.31%, D/E −9.11%. H (−10% from high) and I (RSI < 30) fired at 690.43.
- Resolved STRONG_BUY: 5d n=22, 72.7% hit, +0.89%, worst −8.43% (11-13). 10d n=20, 65.0%, +1.12%, worst −6.12% (11-06). 20d n=15, 86.7%, +2.02%, worst −6.22% (10-22). BUY_WATCH 20d n=29, 69.0%, +0.39%, worst −10.05% (10-23). All ten STRONG_BUYs since 10-16 are −6.1% to −9.6% to date. 10-26 and 10-30 20d resolve next week at about −9%.
- P3 on the live cluster: first fire 10-16 at 761.68. No −2% close within 5d. The first −3% close was 11-05 (734.40, lag 14, signal already downgraded to BUY_WATCH at composite 0.9). A tranche there is now −5.99% and the first tranche −9.35%. A −5% close first came on 11-19 (lag 24, outside the 20d window). This is the 2018+ pattern from section 1: a deeper, downgraded breach after a first fire kept falling.
- Contradiction with a current rule: STRONG_BUY re-fired on 11-06, 11-10, 11-13 and 11-16 *below* the 10-16 first fire. In effect, the live system averaged down four times on re-fires. That is the P8(a) subgroup (P2: re-fires 2018+ P(MAE20 ≤ −3) 36.5%). Every one is now −6.1% to −8.4%. This supports doing P8 next: re-fire / "price below first fire" veto plus a "STRONG_BUY invalidated after −5% within 20d" test.

## 2026-11-18 — P2: maximum adverse excursion (MAE) after STRONG_BUY / BUY_WATCH

**VERDICT: PASS — ready for review (tracking change only; no signal logic touched).** `track_signal_performance.py` now records the worst and best close inside each 5/10/20d window (`mae_pct`, `mfe_pct`), backfills the 448 older rows from gex_log.csv without changing their logged values, adds MAE stats per bucket to the summary, and lists STRONG_BUY/BUY_WATCH calls whose 20d window is still open. PR: `claude/pr-signal-mae` (4 unit tests). The research findings below are **not** proposed as rule changes; they feed P3 and P8.

**Data and method** (`research/p2_mae.py`; output `research/p2_mae_output.txt`, `p2_mae_results.json`):
- Live: regime_log.csv signals 2026-03-30..11-18 (162 days), SPY closes from gex_log.csv (the series the tracker uses). MAE_h = worst close in t+1..t+h vs entry close. Closes only, so intraday lows are missed and MAE is understated.
- Deep: deep_history_backtest_log.csv (1995-10-17..2026-08-21). STRONG_BUY proxy = composite ≥ 1 & RSI < 50 & SKEW > 138 & VIX > 17 (no GEX; same as P1). It fires only from 2010 (SKEW), so "full" = 2010+. BUY_WATCH proxy (composite ≥ 0 & RSI < 57) fires on 39% of days without the GEX leg and is not informative; reported in the output file only. Episode = first fire of a cluster separated by > 10 trading days.

**1. Live (hypothesis-grade; one bull run plus the current drawdown):**

| Signal | h | n | Hit | Avg | MAE avg | MAE worst | P(MAE ≤ −2) | P(MAE ≤ −3) |
|---|---|---|---|---|---|---|---|---|
| all days | 20 | 142 | 63.4% | +1.46 | −1.54 | −6.03 | 33.1% | 19.0% |
| STRONG_BUY | 5 | 21 | 76.2% | +1.34 | −0.60 | −2.73 | 19.0% | 0.0% |
| STRONG_BUY | 10 | 19 | 68.4% | +1.50 | −1.06 | −3.86 | 26.3% | 15.8% |
| STRONG_BUY | 20 | 14 | 92.9% | +2.61 | −0.57 | −3.58 | 7.1% | 7.1% |
| BUY_WATCH | 20 | 28 | 71.4% | +0.76 | −1.61 | −5.09 | 25.0% | 10.7% |

The resolved 20d STRONG_BUY bucket looks low-risk only because it is mostly Jun–Sep bull-run fires (13 of 14). **Every STRONG_BUY since 10-16 with at least 2 days elapsed is underwater to date** (10 fires; 10-22 −4.03% / MAE −4.24, 10-26 −3.88 / −4.09, 10-30 −2.90 / −3.12, 11-03 −2.86 / −3.07, 11-13 −2.77 / −2.99, 11-10 −2.24 / −2.46). When these resolve, the 20d MAE stats will move toward the all-days base. The new `open_20d_windows` list in the summary makes this visible before resolution, which was the point of P2.

**2. Deep proxy: is STRONG_BUY a low-drawdown entry? No; the edge is return, not risk.**

| Era | Set | n | Hit20 | Fwd20 | MAE20 avg | P(MAE20 ≤ −3) | Winners that first dipped ≤ −2 |
|---|---|---|---|---|---|---|---|
| 2018+ | base | 2151 | 67.2% | +1.06 | −2.69 | 33.2% | 24.4% |
| 2018+ | SB proxy, days | 133 | 69.2% | +1.42 | −2.61 | 33.1% | 28.3% |
| 2018+ | SB proxy, first fire (episodes) | 29 | 79.3% | +1.59 | −2.01 | 20.7% | 17.4% |
| 2018+ | SB proxy, re-fires | 104 | 66.3% | +1.37 | −2.78 | 36.5% | – |
| 2010–17 | base | 2013 | 67.3% | +0.97 | −2.05 | 26.5% | 18.6% |
| 2010–17 | SB proxy, days | 10 | 60.0% | +0.30 | −3.26 | 60.0% | 50.0% |
| 2010–17 | SB proxy, episodes | 6 | 66.7% | +0.11 | −3.71 | 50.0% | 50.0% |

- Day-level STRONG_BUY-proxy drawdown risk equals the base rate (2018+: 33.1% vs 33.2%). First fires are cleaner (20.7%); re-fires carry the risk (36.5%). This is the drawdown side of P8(a), with 29 first-fire episodes. 2010–17 counter-era: 10 days / 6 episodes, worse than base on both sides.
- Fixed −3% close stop (exit at the first close ≤ −3%): 2018+ day-level avg +0.87 vs +1.42 holding, 12 eventual winners stopped out; base +0.72 vs +1.06. At episode level the stop changed little (+1.82 vs +1.59, 0 winners stopped). **A tight stop costs return on these dip entries; not recommended.**
- Failure cases (SB-proxy episodes, fwd20 / MAE20): 2025-03-20 −6.91 / −12.20, 2022-04-13 −11.50 / −11.50, 2025-02-21 −5.99 / −8.09, 2022-01-05 −4.65 / −7.93, 2015-12-15 −6.39 / −7.90, 2016-01-04 −5.40 / −7.65. All are slow-grind selloffs (2015-16, 2022, 2025), not single shocks.

**3. A −2% close within 5 days of a STRONG_BUY: warning, or second-tranche entry?**
- SB proxy 2010+: if the first 5 days stay above −2%, 20d hit 78.0% / +1.97% (n=100 days). If they breach −2%, 46.5% / −0.13% from the **original** entry (n=43 days, 14 episodes).
- But from the **breach close** (what you actually know then), holding to entry+20 returned +2.50% avg / +2.47% median, hit 60.5% (2018+: +2.99%, 66.7%, 12 episodes), with a further MAE of −2.60% avg and P(further ≤ −3%) 37.2%. Compare any-day −2% breaches 2010+: +1.75%, hit 68.9%, further MAE −2.87%.
- So the breach is not a sell signal. As a second-tranche point it has higher average payoff than a random −2% breach, but lower hit rate and a 1-in-3 chance of another −3%. That is the P3 question; 14 episodes is not enough to wire it in. Live: 10-30/11-02/11-03 breached on 11-05 (734.40) and are −0.18% from the breach as of 11-18; 11-10/11-13 breached on 11-17 (731.46), +0.22% from the breach. Still open.

**Caveats:** closes only (MAE understated); live n is small and regime-specific; deep proxy has no GEX leg and is effectively 2018+ (133 of 143 fire days); day-level rows overlap; no costs.

**Live check (signal_performance_log.csv recomputed through 11-18; event tracking_log through 11-17):**
- Resolved since 11-14: 3 new outcomes (now 451 rows). STRONG_BUY 20d still n=14 / 92.9% / +2.60% (10-16 −1.01% is the only loss). 10-22 and 10-26 STRONG_BUY 20d resolve 11-19 and 11-20 at about −4%. BUY_WATCH 20d n=28, 71.4%, +0.76% (10-19 −3.50%).
- Event 2026-11-05 (day 8, 11-17): SPY 731.46, first close below the 734.40 trigger; escalation 2/6. Ledger flipped from the 11-14 picture: early A/G −0.40% (max DD −0.40%), confirmation B/C/F (753.01) −2.86%, D/E (759.62) −3.71%. **Confirmation entries are now worse on both sides**, not just more expensive. One event, but it is the first live case where waiting for "stabilization" bought a lower-quality entry, consistent with P0's C1/C2 result.
- Contradiction worth flagging: regime_signal fired STRONG_BUY on 11-13, 11-16 and 11-18 (composite 3.7 → 2.5 → 1.5) while SPY made lower closes, VVIX rose 101 → 121 and HYG/IEF fell. These are re-fires in a cluster that started 10-16, the subgroup with 36.5% P(MAE20 ≤ −3) above. P8(a) is the next item.

## 2026-11-14 — P0b: QUICK ACTION tuning (DEFEND persistence, cost of waiting vs drawdown avoided, "Leaving stocks" since 2007)

**VERDICT: PASS — ready for review (modest).** Require the DEFEND trigger to hold for **2 consecutive days** before quick_action says DEFEND. Across 2007–2026 this cuts switches from 19.5/yr to 12.0/yr. It is better than the 1-day rule on both sides in 2 of 3 eras. In 2010–17 it is worse on drawdown. A second finding matters more for how the card is read: **DEFEND is not a sell signal.** Going to cash on every DEFEND day cost 3.8 pp of CAGR over 2007–2026 (8.83% → 5.05%). It is a "no new adds / don't be first" flag, and the headline should say so. PR #7: `claude/pr-quick-action-defend-2day` (open, not merged).

**Data and method** (`research/p0b_quick_action.py`; output in `research/p0b_quick_action_output.txt`, `p0b_quick_action_results.json`, `p0b_live_replay.csv`):
- **Live replay:** quick_action's decision re-run for each SPY day in gex_log.csv (2026-04-08 to 11-13, 154 days), using only data up to that day. flow_history.csv is the current file, which may include revisions, so dates can differ slightly from the 11-05 replay. That replay had DEFEND on Oct 21–27 + Nov 2; this one has Sep 29, Oct 16–27 and Nov 2.
- **Deep test:** the DEFEND triggers that don't need GEX, rebuilt from flow_history.csv (2007-04-11 to 2026-11-13, 4,932 days). T1 credit breaking = HYG 5d ≤ −1.5%. T2 = VIX/VIX3M > 1 for ≥3 days (the live "backwardation" is VIX3M − VIX < 0, the same thing). T3 "Leaving stocks" = HYG/IEF 10d ≤ −1% AND defensive/cyclical 10d ≥ +3%. T4 = deep-log regime DEFENSIVE/CRISIS (to 2026-08-21). T4 is reported separately because the live regime_signal has never been DEFENSIVE/CRISIS.
- Persistence state machine: ON after k_on consecutive raw days, OFF after k_off consecutive clear days. Overlay = hold SPY, cash the day after a DEFEND close. No costs, no cash yield, price-only SPY. This is an upper bound on what "protect" could mean.

**1. Live replay (hypothesis-grade, one bull run).** HOLD 98, WAIT 43, DEFEND 10, ADD 3; 44 action changes in 154 days. DEFEND triggers: flow-red 9 days, credit5d 1 day. 10d after DEFEND days: n=9, hit 11.1%, avg −1.82%, MAE −2.79%, P(dd ≤ −3%) 44.4%. Base: 54.9% / +0.56% / −1.17% / 11.1%. WAIT 10d: n=37, hit 81.1%, +1.43%, MAE −0.66%; waiting cost upside in this sample. ADD n=3, −0.42%: too few to judge. Four live STRONG_BUY days (10-16, 10-22, 10-26, 11-02) were already overridden to DEFEND by the flow-red rule. quick_action effectively already applies the P8(b) veto on those days.
- 2-day persistence (k_on=2, k_off=1) on live: 10 → 7 DEFEND days, 6 → 2 switches, one episode (10-19..10-27). 10d after: 0/7 hit, −2.43%, MAE −3.39%. It drops two single-day fires. **9-29 (credit5d) was a false alarm** (fwd10 +1.47%, MAE10 −0.45%). **11-02 was a real warning** (MAE10 −2.34% into the 11-05 drop). On this tiny sample that is one gain and one miss.

**2. Deep history: what DEFEND days are followed by** (20d, day level):

| Era | Trigger | Days (%) | Episodes | Hit20 | Fwd20 | MAE20 | P(MAE20 ≤ −5) |
|---|---|---|---|---|---|---|---|
| 2007+ | base | 4912 | – | 65.2% | +0.78 | −2.72 | 17.9% |
| 2007+ | T1 credit5d | 412 (8.4%) | 79 | 61.7% | +1.36 | −4.43 | 33.5% |
| 2007+ | T2 backw 3d | 321 (6.5%) | 30 | 66.4% | +1.74 | −5.93 | 37.4% |
| 2007+ | T3 flow red | 363 (7.4%) | 66 | 63.1% | +0.97 | −4.47 | 33.2% |
| 2007+ | T1∪T2∪T3 | 808 (16.4%) | 96 | 63.0% | +1.29 | −4.26 | 30.8% |
| 2007-09 | T1∪T2∪T3 (base −0.57 / −4.88 / 34.8%) | 248 (36.0%) | 18 | 57.3% | −0.03 | −6.31 | 40.7% |
| 2010-17 | T1∪T2∪T3 (base +0.97 / −2.05 / 12.1%) | 256 (12.7%) | 38 | 66.4% | +2.02 | −2.51 | 19.5% |
| 2018+ | T1∪T2∪T3 (base +1.03 / −2.66 / 17.8%) | 304 (13.6%) | 40 | 64.9% | +1.77 | −4.05 | 32.1% |
| 2018+ | T4 regime | 173 (7.8%) | 10 | 75.7% | +4.08 | −2.50 | 19.7% |

DEFEND days are **volatility flags, not direction flags.** Drawdown risk roughly doubles (P(MAE20 ≤ −5) 30.8% vs 17.9%). But average forward return is *higher* than base in every era except 2007–09, because these are dips that mostly bounce. 39% of raw trigger runs last one day (T1 40%, T3 47%, T2 27%). That is the whipsaw P0b asked about.

**3. Cash-on-DEFEND overlay vs buy & hold** (T1∪T2∪T3):

| Era | Rule | Time out | Switches/yr | CAGR B&H → rule | Max DD B&H → rule |
|---|---|---|---|---|---|
| 2007+ | 1-day (current) | 16.4% | 19.5 | 8.83 → 5.05 | −56.5 → −42.7 |
| 2007+ | **2-day on, 1-day off** | 12.5% | 12.0 | 8.83 → **6.50** | −56.5 → **−34.8** |
| 2007+ | 2-day on, 2-day off | 15.4% | 11.2 | 8.83 → 5.45 | −56.5 → −29.7 |
| 2018+ | 1-day | 13.6% | 19.4 | 12.38 → 7.47 | −34.1 → −22.5 |
| 2018+ | **2-day on, 1-day off** | 9.8% | 10.9 | 12.38 → **9.42** | −34.1 → **−20.9** |
| 2010-17 | 1-day | 12.7% | 18.3 | 11.32 → 7.61 | −19.4 → −14.7 |
| 2010-17 | **2-day on, 1-day off** | 9.1% | 12.0 | 11.32 → 7.44 | −19.4 → **−18.1 (worse)** |

- Every variant of the union costs 2–5 pp of CAGR vs holding. Days spent out of the market had positive net returns (2007+ 1-day: +664.7 pp of up days missed vs 575.2 pp of down days avoided). **So DEFEND should not mean "sell".**
- T2 alone (backwardation ≥3d) is the most efficient single trigger: CAGR 8.83 → 8.66, max DD −56.5 → −47.3, 4.2 switches/yr. T1 alone 1-day: 8.83 → 6.20, max DD barely changes (−54.8). T3 alone: 8.83 → 7.35, max DD −57.2 (no help). T3 with 2-day on/off was the only variant to beat B&H CAGR (9.59; 2018+ 14.85 vs 12.38), but in 2010–17 it lost (9.00 vs 11.32, DD worse). I'm treating that as noise, not a finding.
- Adding T4 (regime) on top changes little: 2-day on, 1-day off 2007–Aug 2026 gives 9.03 → 6.27, max DD −26.0.

**4. "No new adds while DEFEND": buy at the DEFEND start vs wait until it clears** (common endpoint = clear day + 20):

| Rule | Era | Episodes | Median wait | End ret early → late | Late entry price vs early | MAE early → late | P(MAE ≤ −5) early → late | Late better |
|---|---|---|---|---|---|---|---|---|
| 1-day | 2007+ | 189 | 2d | +1.39 → +0.97 | +0.40% | −3.57 → −3.05 | 27.0 → 22.8% | 34.4% |
| 2-day on | 2007+ | 116 | 3d | +1.35 → +0.91 | +0.43% | −4.16 → −3.28 | 28.4 → 25.0% | 30.2% |
| 2-day on | 2018+ | 47 | 2d | +1.38 → +0.84 | +0.53% | −4.64 → −3.76 | 31.9 → **34.0%** | 27.7% |
| 2-day on | 2010-17 | 48 | 3d | +2.11 → +1.48 | +0.61% | −2.60 → −2.29 | 16.7 → 14.6% | 35.4% |

Waiting for DEFEND to clear costs about 0.4–0.6% of upside and cuts average drawdown by 0.3–0.9 pp. That fits the "a bit late is fine" philosophy; this is the trade being made. The 2-day rule gives slightly more drawdown relief at the same cost (2007+), but in 2018+ the tail measure, P(MAE ≤ −5), got slightly worse. Small edge, not a big one.

**Failure cases (T3 "Leaving stocks" episodes since 2007, fwd20 / MAE20):** the rule caught 2008-09-15 (−15.60 / −26.31), 2020-02-25 (−22.23 / −28.69), 2018-12-13 (−3.00 / −11.69) and 2022-08-26 (−10.12 / −10.12). It also fired before many quick rebounds: 2011-09-30 (+13.65), 2009-02-23 (+10.14 after −8.76 first), 2015-09-28 (+10.10), 2022-11-09 (+5.91), 2025-04-03 (+5.60 after MAE −7.49). 2026-10-16 just resolved at −1.16 / −3.96. Of 66 episodes, 44 had a positive fwd20.

**What I'm proposing (PR):** (a) DEFEND only when a DEFEND trigger fired today AND yesterday. A first-day trigger appends a heads-up line to the headline (e.g. "DEFEND trigger today: credit5d; DEFEND if it holds tomorrow") but leaves the action as computed otherwise. (b) Headline changes from "protect what you have" to "No new adds until this clears. Not a sell signal on its own." Not proposed: any change to ADD/WAIT (live n=3 ADD), or to the trigger thresholds.

**Caveats:** the overlay is a cash-switch proxy, but the card's real meaning is "no adds", so CAGR numbers overstate the stakes. GEX-based ADD/WAIT can't be tested before 2026. SPY is price-only (no dividends) and cash earns nothing in the overlay; these two simplifications roughly offset. T2 already has its own 3-day persistence, so the 2-day rule mostly affects T1/T3. 2010–17 is the counter-era on max drawdown. Live evidence is 2 dropped single-day fires (one right, one wrong).

**Live check (signal_performance_log.csv through 11-13; event tracking through 11-13):**
- STRONG_BUY resolved: 5d n=20, 80.0% hit, +1.53%, worst −2.60%. 10d n=17, 76.5%, +1.96%, worst −3.86%. **20d n=14, 92.9%, +2.60%. First 20d loss: 10-16 STRONG_BUY at 761.68 → −1.01% (11-13).** 10-30 STRONG_BUY 10d −0.13%; 11-06 STRONG_BUY (735.40, comp 2.1) 5d +2.53%. BUY_WATCH 20d n=27, 74.1%, +0.92%; 10-14/10-15 BUY_WATCH 20d −1.83%/−1.49%.
- Event 2026-11-05 (day 6): early entries A/G 734.40 at +2.67%, max DD 0.0%. Confirmation B/C/F 753.01 at +0.13% (worst −0.42%). D/E (GEX > 0 / above zero gamma) 759.62 at −0.74%. Waiting for confirmation has cost 2.5–3.4% so far with no drawdown avoided. One event; consistent with P0/P1 and section 4 above (waiting is cheap on average but not free).
- Contradiction worth flagging: today's quick_action is WAIT on STRONG_BUY with defensive/cyclical 10d at +4.30% and SMH/SPY 10d −6.67%, but HYG/IEF 10d is +1.27, so not red. The flow-red rule requires credit, which is what protected against a false DEFEND here. The 11-11 GEX flip positive reversed on 11-12 (P7 trap repeated live).

## 2026-11-11 — P0: "rotation shakeout" flag (SMH/SPY 10d ≤ −6% AND RSP/SPY 10d ≥ +2.5%), properly validated

**VERDICT: inconclusive. Do not wire this in as a buy rule or a veto yet.** As a heads-up it does raise the odds of a near-term dip (a ≥3% drawdown within 10 days on 42.1% of fire days vs a 19.0% base). But the "shakeout, then bought" upside from the 11-05 first read only holds at the exact thresholds first picked, and it falls apart at neighboring ones. None of the three confirmation entries I tested improved the trade-off between waiting and drawdown. Credit (HYG/IEF) looks like the right thing to split on, but it rests on 4 episodes, 2 bad and 2 fine.

**Data and method** (`research/p0_rotation_shakeout.py`; raw output in `research/p0_rotation_shakeout_output.txt`, `p0_rotation_shakeout_results.json`):
- `flow_history.csv`, 1999-01-04 to 2026-11-10. The 11-11 row is an intraday partial bar and was dropped. Both legs exist from 2003-05-15, which gives 5,891 valid days with 20d forward data. SPY closes come from flow_history; they differ slightly from the tracker's (e.g. 11-05 733.00 vs 734.40).
- Fwd h = SPY close-to-close. MAE h = worst close in the next h days vs entry. Episode = first fire day of a cluster whose fire days are separated by >10 trading days. "Family" = the looser SMH ≤ −5 / RSP ≥ +1.5, used to get more episodes for the separator and confirmation tests.

**1. Rule R as specified (20d unless noted)**

| Scope | n | Dip ≥3% in 10d | Hit10 | Fwd10 | Hit20 | Fwd20 (med) | MAE20 | P(MAE20 ≤ −5%) |
|---|---|---|---|---|---|---|---|---|
| base 2003+ | 5891 days | 19.0% | 62.2% | +0.41 | 65.8% | +0.80 (+1.34) | −2.52 | 15.4% |
| R, day level | 19 days | 42.1% | 57.9% | +0.64 | 89.5% | +2.73 (+3.38) | −3.06 | 26.3% |
| R, episode level | 6 eps | 33.3% | 50.0% | −0.03 | 83.3% | +1.84 (+2.26) | −3.01 | 33.3% |
| R 2018+, day level (base 2018+: 20.9% / 66.7% / +1.03 / 17.8%) | 17 days | 41.2% | 58.8% | +0.96 | 88.2% | +2.76 | −2.98 | 29.4% |

Fire rate: 30 days (0.51% of valid days), 7 episodes. The 7th (2026-10-16) is still open. By era: 2 fire days in 2003–09, **0 in 2010–17**, 17 in 2018+. In practice this is a post-2018 pattern, and "by era" can't be checked any further than that.
Episodes (fwd5/10/20, MAE10/20): 2009-05-08 −4.59/−4.26/+1.27, −4.62/−4.62 · 2021-03-04 +4.47/+3.92/+6.35, +1.33/+1.33 · 2024-07-19 −0.83/−2.93/+0.97, −2.93/**−5.76** · 2024-09-04 +0.63/+1.90/+3.25, −1.92/−1.92 · **2025-03-03 −3.97/−2.85/−4.18, −5.54/−5.54** · 2026-07-28 +4.11/+4.01/+3.38, −1.54/−1.54 · 2026-10-16 (open): −3.96% max drawdown to the 11-05 close.

**2. Threshold sensitivity, episode level (the key result).** Fwd20 is above base only in the RSP ≥ +2.5 / SMH ≤ −6 or −7 corner (+1.84) and at RSP ≥ +3.5 (n=2). The neighbors are flat or negative: SMH −4/RSP 2.5: −0.46 (MAE20 −4.71); −5/2.5: −0.17 (−4.28); −6/1.5: −0.55 (−4.09); −7/1.5: −1.36 (−4.73). SMH weakness alone: +0.25 to +1.19, roughly base, with worse MAE (−2.7 to −3.9). So the upside is a cherry-picked corner. The dip-risk side is more stable: at day level, a ≥3% dip within 10d occurs on 27–48% of fire days across every combo vs 19% base. (At episode level it ranges 0–62.5%, noisy.)

**3. What separates the bad cases (family, 15 episodes)**
- HYG/IEF 10d ≤ −1 at the flag: 2 episodes (2008-09-05, 2025-02-27), both bad: fwd20 −7.19, MAE20 −8.53. HYG/IEF > −1: 13 episodes, hit20 84.6%, fwd20 +1.95, MAE20 −2.22, P(MAE20 ≤ −5) 15.4%, the same as base.
- Day-level robustness: family & HYG/IEF 10d ≤ −0.5: 19 days, hit20 42.1%, fwd20 −3.08, P(MAE20 ≤ −5) 52.6%, vs credit selling alone (any day 2007+) at 62.5% / +0.76 / 22.8%. The rotation-plus-credit combination looks worse than credit alone. **But those 19 days are just 4 episodes:** 2008-09 ✗, 2025-03 ✗, and 2024-08 (yen unwind, fwd20 +2.8 to +6.7) ✓ and 2024-09 ✓. So the split is 2-for-4, and it is a hypothesis, not a rule.
- SPY 10d ≤ −3% at the flag: 3 episodes, hit20 33.3%, fwd20 −2.00. SPY already ≥5% off its 60d high: 5 episodes, fwd20 −1.33. Both small n.
- Worst family cases by MAE20: 2008-09-05 −11.32, 2022-04-11 −9.49 (credit calm, −0.11, so credit would *not* have caught it), 2024-07-18 −6.38, 2025-02-27 −5.75.

**4. Heads-up, then wait for confirmation?** All 15 family episodes, common endpoint flag + 30d. The confirmation definitions were fixed before I looked at results.
- Early entry at the flag close: avg −1.09% (median +1.24%), avg MAE −5.93%, P(MAE ≤ −5%) 40.0%. The family as a whole is not a buy signal over 30 days.
- C1 "semis back" (SMH/SPY 5d > 0): confirmed 15/15, median lag 6d, entry +0.41% above the flag. End −1.60 vs early −1.09; MAE −5.33 vs −5.93; P(MAE ≤ −5) 40% vs 40%. **No drawdown avoided, small cost.**
- C2 "trend back" (SPY > SMA10): 15/15, lag 3d, entry +1.07% above. End −2.15 vs −1.09; MAE −6.34 vs −5.93. **Worse on both sides.**
- C3 "dip ≥2% then +1% up day": 9/15, lag 7d, entry −1.29% below the flag. On those 9: end −2.95 vs early −4.16, MAE −7.09 vs −8.87. But the 6 episodes it never entered averaged +3.52% early, so across all 15 C3 nets about −1.77% vs early −1.09%. It buys the dips that keep going and misses the ones that don't.
- Conclusion: none of these confirmations is "whale confirmation". When SMH/SPY turns back up for 5 days, that does not tell you institutions are back.

**What this means for the live rules (feeds P8):** the Oct 16–26 STRONG_BUY cluster (761.68–763.86) fired while R was ON *and* HYG/IEF 10d was −1.48 to −2.04, which is the 2008-09 / 2025-03 subgroup. Those entries were −3.7% to −3.9% by 11-05. By 11-04 to 11-10, R is on again but HYG/IEF 10d is only −0.34 to −0.87, so credit is not confirming. A "rotation AND credit selling" veto on STRONG_BUY would have blocked the Oct cluster. But historically it would also have blocked the Aug-2024 rebound (+5.5–6.7% over 20d). It should be tested as P8(b), with fire-rate cost, not wired in from this run.

**Caveats:** n=6 episodes for R and 15 for the family; 0 fires in 2010–17; overlapping windows inflate day-level n; the 11-05 first-read numbers (42% dip / median +3.4%) reproduced at day level (42.1% / +3.38%), but the episode-level and sensitivity views are much weaker; the GEX leg is not in flow_history.

**Live check (signal_performance_log.csv through 11-10; event tracking_log through 11-10):**
- Resolved STRONG_BUY: 5d n=19, 78.9% hit, +1.47%, worst −2.60%. 10d n=16, 81.2%, +2.09%, worst −3.86%. 20d n=13, 100%, +2.88%, worst +1.00% (the 20d bucket has not reached the Oct fires yet). BUY_WATCH: 5d n=29, 55.2%, +0.42%; 10d n=29, 65.5%, +0.27%, worst −4.19%; 20d n=25, 80.0%, +1.13%.
- Newly resolved since 11-07: 10-26 STRONG_BUY 10d −1.26%; 11-02 STRONG_BUY 5d +0.14%; 11-03 STRONG_BUY 5d −0.63%. The Oct cluster's 10d outcomes are −0.88, −3.86, −1.26 (10-16/22/26). The 20d outcomes resolve 11-13 to 11-24.
- Event (day 3, 11-10): STABILIZING, 4/6 stabilization, 0/6 escalation. Early entries A/G (734.40) +2.11%. Confirmation entries B/C/F (753.01) −0.42%. Here the cost of waiting for confirmation was 2.5%, and it bought no drawdown protection because the trigger close was the low (max DD after A = 0.0%). That matches the P1 finding (waiting costs ~1–2%) and the C1/C2 results above. One event, so a hypothesis.
- Contradiction worth flagging: `regime_signal` went STRONG_BUY on 11-06 and 11-10 while rule R was ON (SMH/SPY 10d −9.0 / −11.0, RSP/SPY +3.1 / +4.2). The 11-10 STRONG_BUY came at composite 4.7 and VIX 19.5, the same profile as the Oct losers. Credit is calmer this time (HYG/IEF 10d −0.44 vs −1.5 to −2.0 in Oct). The 11-11 intraday print (~762, partial bar, not used in any number above) is above both entries.

## 2026-11-07 — P1: STRONG_BUY macro gate with vol_score removed (composite-ex-vol >= 1 vs composite >= 1)

**VERDICT: rejected. Keep the current `composite >= 1` gate.** Removing vol_score from the gate adds a small number of coin-flip setups with roughly double the drawdown risk. The vol leg is not a useful confirmation step either: waiting for it costs about 1.2% and does not reduce drawdown. Neither version of the gate explains the live Oct 16–Nov 3 losers. Those fired with composite 4.5–4.7, far above either threshold.

**Why P1 before P0:** the mission names P1 explicitly, and P1 is the direct question raised on 11-05 ("the gate penalizes the panic STRONG_BUY is meant to buy"). P0/P0b are still open and come next.

**Data and method** (`research/p1_vol_gate.py`, `research/p1_confirmation_wait.py`; raw output is in `research/*_output.txt` and `p1_vol_gate_results.json`):
- `deep_history_backtest_log.csv`, 7,762 days, 1995-10-17 to 2026-08-21. GEX has no history, so the setup is the non-GEX legs of STRONG_BUY: RSI<50 (the backtest's own simple 14-day RSI), SKEW>138, VIX>17. This is a proxy. The live rule also needs GEX < −10B.
- vol_score is not stored in the log. I recovered it exactly as (composite − 1.5·credit − flow − growth − skew)/1.2, with the other legs taken from regime_analyzer's own `score_*` functions. 1,278 rows could not be recovered because composite was clamped at +8. 16 of those are setup days, but all have ex-vol ≥ 6, so they land in the same group under both gates and no classification changes.
- Groups among setup days: **A** = current gate passes (comp ≥ 1). **B** = blocked *only* by vol (comp < 1 but ex-vol ≥ 1); this is the group the proposal would add. **C** = blocked by non-vol legs (ex-vol < 1). **NEW** = A + B. Forward return and MAE come from SPY closes. MAE = worst close within the next h days vs the entry close. Episode = first day of a cluster of fire days separated by more than 10 trading days.
- **by_era:** SKEW > 138 occurred on only 2 days before 2010, so the setup never fires pre-2010. In practice this is a post-2010 rule. Pooled "full" ≈ 2010+.

**Results, 20-day horizon, day level** (base = all days in the same era):

| Era | Group | Days (% of days) | Episodes | Hit | Avg fwd | Avg MAE | P(MAE ≤ −3%) |
|---|---|---|---|---|---|---|---|
| full | base | 7762 | – | 63.8% | +0.77% | −2.75% | 34.5% |
| full | A current gate | 147 (1.89%) | 35 | 68.5% | +1.34% | −2.66% | 35.0% |
| full | **B vol-only block** | 16 (0.21%) | 9 | **50.0%** | +0.88% | **−3.98%** | **62.5%** |
| full | C non-vol block | 26 (0.33%) | 10 | 80.8% | +2.00% | −2.28% | 26.9% |
| full | NEW ex-vol gate | 160 (2.06%) | 34 | 66.7% | +1.29% | −2.75% | 37.8% |
| 2018+ | base | 2171 | – | 67.2% | +1.06% | −2.69% | 33.2% |
| 2018+ | A current gate | 137 (6.31%) | 29 | 69.2% | +1.42% | −2.61% | 33.1% |
| 2018+ | B vol-only block | 13 (0.60%) | 6 | 53.8% | +1.14% | −4.12% | 61.5% |
| 2018+ | NEW ex-vol gate | 147 (6.77%) | 28 | 67.8% | +1.40% | −2.70% | 35.7% |
| 2010–17 | A current gate | 10 | 6 | 60.0% | +0.30% | −3.26% | 60.0% |
| 2010–17 | B vol-only block | 3 | 3 | 33.3% | −0.29% | −3.37% | 66.7% |

At 10 days the picture is the same: B hit 50.0%, MAE −2.65%, P(MAE ≤ −3%) 50.0%, vs A at 59.2% / −1.87% / 27.2% (full). At the episode level (20d, full), NEW looks a bit better than A (79.4% / +1.83% / MAE −1.83% vs 77.1% / +1.33% / −2.30%), but that is 34 vs 35 episodes differing by a handful, and B's own episodes hit only 55.6% (5/9).

**The 9 B episodes (the days the proposal would turn into STRONG_BUY), fwd20 / MAE20:** 2015-12-11 −4.07/−4.93 ✗; 2016-01-08 −3.39/−3.39 ✗; 2016-06-24 (Brexit) +6.60/−1.79 ✓; 2022-04-27 −4.77/−6.66 ✗; 2024-08-05 (yen unwind) +6.71/+0.25 ✓; 2024-10-31 +5.96/+0.21 ✓; 2025-03-03 −4.18/−5.54 ✗; 2025-04-03 +5.60/**−7.49** ✓ (eventually); 2026-03-27 +12.79/−0.33 ✓. All 4 failures were VIX 22.8–31.6 days in an ongoing decline (2015-16 and 2022 bear legs, early Mar-2025). The wins include sharp one-off shocks (Brexit, Aug-2024 yen unwind, Apr-2025 tariffs) at similar VIX levels (23.2–38.6). The ex-vol composite cannot tell these apart: 2.0–3.0 for the failures vs 1.5–3.5 for the wins.

**Is the vol gate a useful "wait for confirmation" step? No.** For the 9 B episodes, waiting for the first later day with comp ≥ 1 took 1–13 days (all 9 confirmed within 20). Median cost of waiting was +1.56% (mean +1.21%). Mean MAE20 was −3.30% entering early vs −3.29% entering on confirmation, so no drawdown was avoided. To a common endpoint (blocked day + 20), early averaged +2.36% vs late +1.15%. The failures (2015-12, 2022-04, 2025-03) kept falling after confirmation, with late MAE −7.9%, −9.2% and −12.5%. A one-notch VIX drop is not confirmation of institutional buying.

**Side finding (not tested properly, logged as a backlog idea):** RSI depth matters more than the vol gate. 2018+, group A with RSI < 40: 52 days / 17 episodes, 20d hit 88.2%, avg +3.18%, MAE −2.03%, vs RSI < 50 at 69.2% / +1.42% / −2.61%. Without GEX, A at RSI < 50 is only marginally better than base (69.2% vs 67.2% hit), so in the live rule GEX < −10B and/or RSI depth must be doing most of the work.

**Caveats:** GEX leg missing (proxy setup); n(B) = 9 episodes; the deep log ends 2026-08-21, so the Nov-2026 event is outside it; the RSI method (simple average) may differ slightly from the live tracker's; overlapping 20-day windows at day level inflate apparent n.

**Live check (signal_performance_log.csv, resolved through 2026-10-30; tracking data through 11-06):**
- Resolved STRONG_BUY: 5d n=17, 82.4% hit, +1.67%, worst −2.60%; 10d n=15, 86.7%, +2.31%, worst −3.86%; 20d n=13, 100%, +2.88%. BUY_WATCH: 5d n=29, 55.2%, +0.42%; 10d n=29, 65.5%, +0.27%, worst −4.19%; 20d n=25, 80.0%, +1.13%.
- The first losses have resolved: 10-22 STRONG_BUY 10d −3.86%; 10-26 5d −1.40%; 10-30 5d −2.60%; 10-23 BUY_WATCH 10d −4.19%.
- Every STRONG_BUY from 10-16 to 11-03 (7 fires, SPY 751.96–763.86) is underwater against 11-06's 735.40, from −2.20% to −3.73%, with worst close −2.34% to −3.86%. **All 7 had composite 4.5–4.7 (vol_score 0 to +1), so neither gate version would have blocked them.** They fired at moderate VIX (18.4–21.2) and repeatedly over 3 weeks while price drifted lower and SMH/SPY was breaking down (P0). That is "early", not "confirmed", and it contradicts the philosophy more than the vol gate does. This is the real accuracy gap: see new backlog item P8.
- 11-05 was a B day (comp 0.9, ex-vol 4.5, GEX −19.4B, RSI 35.5) at 734.40. The current gate passed on 11-06 at 735.40 (comp 2.1). Cost of the one-day delay so far: +0.14%. Event state UNRESOLVED, 0/6 escalation, 0/6 stabilization, and no confirmation entry rule has fired yet.
- Note: `signal_performance_summary.json` still only reports hit rate and average return (no MAE); that is P2.

## 2026-11-01 — Idea #8 (ROC early-warning layer): independent re-test on deep-history data

**VERDICT: inconclusive — NOT ready for review; wiring into regime_analyzer.py not done.**

**Setup problems (stated plainly):**
- `claude/gex-tracker-notes.md` does not exist on this branch or on main, so the 2026-08-25 ROC validation record and any "already wired" status could not be read. `grep` finds no `composite_5d_chg` / `hyg_5d_pct` anywhere in the repo, so the layer is not wired into `regime_analyzer.py` (it only has `hyg_5d_change`).
- Sandbox egress allowlist blocks Yahoo, FRED and cftc.gov (HTTP 403 from proxy). Ideas 1, 3, 4, 5 (VIX3M), 7 cannot be tested here. Not faked.
- `macro_history.csv` ends 2026-08-17 and `deep_history_backtest_log.csv` ends 2026-08-21, so there is nothing newer than ~10 weeks old to evaluate.

**What was tested:** definitions reconstructed from the names: `composite_5d_chg` = 5-day change in composite_score; `hyg_5d_pct` = 5-day % change in HYG. Event = SPY falls >=8% (close to the min of the next 20 trading days). Source: `deep_history_backtest_log.csv`, 7762 days, 1995-10-17 to 2026-08-21; HYG exists only from 2007-04-11. Fire counts are days; clusters = fires separated by >30 days.

| Era | Trigger | Days fired | Clusters | P(event \| fire) | Base rate |
|---|---|---|---|---|---|
| full | composite_5d_chg <= -3 | 265 (3.4%) | 79 | 15.8% | 8.0% |
| full | hyg_5d_pct <= -2 | 247 (5.1%) | 37 | 24.7% | 8.2% |
| 2010+ | composite_5d_chg <= -3 | 195 (4.7%) | 57 | 12.3% | 6.2% |
| 2010+ | hyg_5d_pct <= -2 | 151 (3.6%) | 27 | 15.2% | 6.2% |
| 2020+ | composite_5d_chg <= -3 | 103 (6.2%) | 28 | 18.4% | 8.1% |
| 2020+ | hyg_5d_pct <= -2 | 64 (3.8%) | 8 | 29.7% | 8.1% |
| 2020+ | both (c5<=-3 & h5<=-1) | 55 (3.3%) | 16 | 25.5% | 8.1% |

(Other thresholds -2/-4 and -1/-1.5 were run too; same direction.)

**Findings:**
- Real but modest lift: a fire raises P(>=8% drop in next 20d) about 1.5-3x over base. But 70-88% of fires are NOT followed by such a drop (false-positive rate by this definition), and the 2010+ lift is weaker than full-history (pooled-vs-recent check: lift shrinks, e.g. 15.8% -> 12.3%).
- Lead time in the two benchmark crashes is poor. COVID: composite_5d_chg first hit -7.1 on 2026-02-26 (SPY 311.5 vs ~337 on 02-20, already ~-7.6% off the high); hyg_5d_pct did not reach -1 until 2020-03-09 (SPY 274). 2025: composite_5d_chg was -2.4 on 02-24 and -2.2 on 03-06 (SPY 597 / 573 vs 611 on 02-18), HYG 5d never below about -1.4% until 04-03, i.e. after the low-volatility drop was under way. These are coincident-to-slightly-leading, not early.
- Fires also precede positive average 20d returns (avg fwd20 +1.77% for c5<=-3 vs +0.77% unconditional full history): the signal catches sharp dips that often bounce, so it is not a de-risk signal by itself, and is not a bottom signal either (bottom/risk-on turn was not tested this run).
- Caveat: event definition and thresholds are mine, not the 08-25 validation's; I cannot say whether that validation used a different target. Differences vs it should be reconciled once the notes are restored.

**Next:** restore notes file; wire columns as live-accumulating (do not use for sizing yet).

**New backlog items added:** see IDEA_BACKLOG.md (3).
