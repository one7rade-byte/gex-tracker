# Idea Backlog (top = next)

## PRIORITY — beat SPY (added 2026-12-25, Simon: grow the portfolio faster than SPY with good risk)
- B1. [TESTED 2026-12-26 — REJECTED, see WEEKLY_RESEARCH_LOG.md, research/tqqq_sleeve/] One-way trim of a TQQQ sleeve back to target. 2010 real w33: trim 1.5x 49.1x/-54.1% vs hold 93.6x/-77.9% vs QQQ 15.6x/-35.6% vs SPY 6.85x/-34.1%; DD saving rests on single trades (skip the 2013 trim = hold); 1999 edge = 1 trade; trim beat hold in 2/17 rolling decades. No trim rule.
- B2. [TESTED 2026-12-30 — WORTH WIRING IN as a sizing guide, awaiting Simon (S6, PR claude/pr-tqqq-sleeve-size); see WEEKLY_RESEARCH_LOG.md, research/tqqq_size/] SPY core + TQQQ rebalanced yearly: 5% (cutoff ~7%) keeps every bear since 1999 within SPY DD -10 pts; 15% (~18%) only for 2022-type bears / 2010+ real. 1999 sim +5% 8.13x/-62.0% vs SPY 5.73x/-56.5%; 2010 real +15% 15.76x/-40.6% vs SPY 6.85x/-34.1% (QQQ 15.59x/-35.6%). 5% cap rests on 2000-02 alone (LOO). Drifting sleeve fails at every w; QQQ core fails even at 0%.
- B5. (new 2026-12-30, from B2) Size a DEEP-DROP-ONLY TQQQ sleeve (Simon's actual rule: TQQQ only in deep drops, bought at the deep-drop switch, rolled into SPY on recovery) under the same SPY-10 bar, vs the always-held 5% sleeve. B2 sized only an always-held sleeve.
- B3. Individual stocks (Mag 7): bank gains back into the index after a recovery vs holding. Needs per-stock daily history (fetch via workflow_dispatch). Survivorship bias: compare within the group.
- B4. Index core: SPY vs QQQ vs a SPY/QQQ mix as the base, with the current dip plan on top. (2026-12-30, from B2) QQQ core fails the SPY-10 bar at any size from 1999 (-83% in 2000-02) and misses by 0.2 pt in 2022 from 2010; on 2010 real QQQ alone matched SPY+15% TQQQ with less DD, and 45% QQQ beat SPY+5% TQQQ on both. Test the SPY/QQQ mix frontier under the same bar.

## PRIORITY — signal accuracy (added 2026-11-05 by Simon's request)
Context: on 2026-11-05 SPY fell 4.4% to 734.40, yet regime_signal said only BUY_WATCH. STRONG_BUY had fired
Oct 30–Nov 3 at 751–755, which is now underwater (the first live loss after 13/13). Root cause: STRONG_BUY requires
composite >= 1, and composite collapsed 5.9 -> 0.9 almost entirely from vol_score (+2 -> -3). Credit and growth
were unchanged. The gate penalizes the very panic STRONG_BUY is meant to buy. Simon's philosophy: "don't be first,
don't be last, follow the whales". Confirmation over earliness.
Event data lives on branch claude/event-2026-11-05 (research/event_2026_11_05/), updated daily.

P0. [TESTED 2026-11-11 — inconclusive, see WEEKLY_RESEARCH_LOG.md] SMH/RSP rotation shakeout. Dip risk ~2x base
    (42% vs 19% day-level), but the 20d upside only holds at the original thresholds (neighbors negative); confirmations
    C1/C2/C3 don't help. Credit split (HYG/IEF 10d <= -1) 2-for-4 episodes. flow_history.csv remains the data source
    for the items below.
P0b. [TESTED 2026-11-14 — PASS (modest), PR claude/pr-quick-action-defend-2day; see WEEKLY_RESEARCH_LOG.md] DEFEND needs
    2 consecutive trigger days (switches 19.5 -> 12.0/yr 2007+; better both sides 2007+/2018+, worse max DD 2010-17).
    DEFEND is a vol flag, not a sell: cash-on-DEFEND cost 3.8pp CAGR 2007+. Headline reworded to "no new adds".
P0g. (new 2026-11-28) CROSS-ASSET MONEY FLOW, forward track + refine. money_flow.py / research/money_flow/FINDINGS.md.
    Standing principle from Simon: nothing goes on the dashboard untested; every addition must show where money is moving
    across assets (stocks, bonds, gold, credit, dollar, commodities, crypto) and be backtested for de-risk / add-risk value.
    Score bottom 20% -> 30.1% chance of a 10%+ drop in 120d vs 12.2% top 20% (2010+). Risk-on trigger fired after the
    low in 6/6 drops. (b) [TESTED 2026-12-19 — inconclusive, see log] independent of curve caution (corr -0.03; F-only
    drop10 2.0-2.8x neither), but "half on C or F" costs 1.77pp/yr in 2010-17 -> no sizing rule. Spun off P12.
    Still to do: (a) log the score daily and compare live vs backtest monthly; (c) add BTC and oil as pairs only if they
    improve the out-of-sample result; (d) test the trigger for sizing TQQQ adds.
P12. (new 2026-12-19, from P0g(b)) FLOW SCORE AS A STRONG_BUY RISK GRADE, hypothesis. Flow pct >= 50 at the fire:
    P(MAE20<=-5) 0-5% vs 21-27% for pct<50 in SB/SB40 2018+ and SBX50/SBX40 both eras, same avg fwd20 (SB 2018+ +1.44 vs
    +1.52). Live 20d: pct>=50 10/10 +3.03, pct<50 3/13 -2.28 (2 regimes only). Counter-case: 12-14/12-16 STRONG_BUYs at
    pct ~5-6 are +4.3/+4.5% at 12-18. Proposed use if it holds: label only ("flows supportive: full size" vs "flows
    defensive: stage the entry"), never a veto. Pass bar (fixed now): by ~Mar 2027, live STRONG_BUY 20d fires at pct<50
    show P(MAE20<=-3) >= 2x the pct>=50 fires AND 12-14/12-16-type fires (pct<20, RSI<40) don't resolve better than
    pct>=50 fires; and the deep re-run through Dec 2026 keeps the MAE gap's bootstrap CI above zero in SB 2018+.
    (2026-12-23) The deep re-run can now use research/deep_proxy_extended.csv (deep log + live splice, validated on overlap).
P0f. (new 2026-11-27) YIELD CURVE REGIME, forward track and refine. yield_curve.csv (Treasury 2y/3m/10y, 1990+, daily) and
    research/yield_curve/FINDINGS.md: since 2010 the bear flattener is the weakest SPY regime (+3.3% 120d, 32% chance of a
    10%+ drop); the bull steepener flips by era (pre-2010 -4.9% / 56%, 2010+ +11.0% / 12.8%). Ideas: (a) does credit
    (HYG/IEF) separate "something broke" bull steepeners from "insurance cut" ones? (b) 10y-3m spread vs 10y-2y;
    (c) un-inversion + 250d (n=3, so weight carefully); (d) use research/yield_curve/DGS2_fred_1976.csv to extend the
    2y back to 1976 if an index series back to 1976 can be found. Informational on the dashboard until something passes.
P0e. (new 2026-11-25) DE-RISK FORWARD TEST REVIEW, monthly (first full review once 120 sessions have resolved, ~mid-2027).
    research/derisk/: backtest 2007+ found no warning good enough for a trim rule (credit_lead 47.4% and semis_lead 42.4%
    10%+ drop odds vs 25% base, but trimming on them changed CAGR/maxDD very little). Rules FROZEN 2026-11-25; forward_test.py
    logs them daily. Each month: report forward_summary.json vs the backtest, note any warning that fired before a real drop,
    and do NOT retune thresholds. Pass bar: 12+ months resolved, >= 1.5x base rate, fired before the next real drop.
P0d. (new 2026-11-24) GEX AT THE LOW, a live-only hypothesis. At the 2026-11-20 flush (SPY 689.81, RSI 29.4, VIX 35.9)
    price made a new low while SPY GEX got LESS negative (-20.0 -> -13.2): dealers covering into the low. The 2026-03-30 low
    (RSI 22.8, GEX -3.5) looked similar. GEX history only starts 2026-03-30, so this can't be backtested. Track it on every
    future RSI<30 day: GEX change vs the prior day, VIX, next 5/10/20d return, and whether the low held. Also see
    research/rsi_divergence/FINDINGS.md: RSI bear divergence has no edge as a crash warning (present before 82% of all highs);
    first oversold is undercut within 60d 85% of the time.
P0c. (new 2026-11-15) NEWS SHOCKS / DIP QUALITY (live on main; dip_quality.py, research/news_shock/FINDINGS.md).
    6,163 S&P 500 shock drops since 2010. Bad news alone is ~50/50 vs SPY over 60d. The score (logistic, trained
    2010-18) is a modest edge on 2019+: top band beat SPY 54.8% vs 39.4% for the bottom band, test AUC 0.553.
    Clearest pattern: market also weak AND stock already beaten down = 60.5% / +4.0% median; stock-specific overnight
    gap <= -5% in a calm market near highs = 44.7% / -1.3% (post-news drift). Mag 7: the score does NOT rank them
    (AUC ~0.53), but 56.5% beat SPY at 60d and 64.5% at 120d, so they're judged on that record. To do:
    (a) SEC 8-K event type + XBRL revenue trend: SEC returns 403 to GitHub Actions IPs (both www.sec.gov and
        data.sec.gov). Simon can add sec.gov + data.sec.gov to the session's allowed domains; then fetch from the
        sandbox and merge on (ticker, date). Expected to be the biggest improvement (earnings vs no-filing news).
    (b) Survivorship bias: current S&P members only. Find a free historical-constituents source and quantify the bias.
    (c) Multi-day news slides (e.g. NVDA -12.7% over 5 days, Nov 2026, no single 6% day) aren't covered. Study them.
    (d) Re-run news_shock_study.yml + fit_dip_quality.py quarterly to resolve outcomes; track live accuracy of the
        verdicts in dip_quality.json. Propose changes as a PR.
P1. [TESTED 2026-11-07 — rejected, see WEEKLY_RESEARCH_LOG.md] composite-ex-vol gate. Keep composite>=1.
P2. [TESTED 2026-11-18 — PASS (tracking), PR claude/pr-signal-mae; see WEEKLY_RESEARCH_LOG.md] MAE/MFE now in
    track_signal_performance.py + open_20d_windows list. STRONG_BUY proxy MAE = base (2018+ P(MAE20<=-3) 33.1% vs 33.2%);
    first fires 20.7%, re-fires 36.5%. -3% close stop costs return. Do not add a stop rule.
P3. [TESTED 2026-11-21 — inconclusive, see WEEKLY_RESEARCH_LOG.md] Second tranche after a first fire. Shallow add
    (-2% in 5d) ~= base after 2010; deeper adds worse; -5% within 20d of a first fire is a below-base add in all 3 eras
    (SBX n=19). SB proxy first fires: tranche does not pay (n=7). All-in at first fire has the best total return.
    No tranche rule. "Don't average down a failed STRONG_BUY" moved into P8(d).
P4. [DONE 2026-11-05 on main, a8606d1] Fix the stale HYG 5d bug: regime_analyzer.hyg_5d_change reads macro_history.csv, frozen since 2026-08-17, so
    every "HYG dropped $X in 5 days" warning since then is false (true 5d on 11-05 was -0.39%). Compute it from
    gex_log.csv's hyg column. Small PR with a test.
P5. [TESTED 2026-11-25 — inconclusive, see WEEKLY_RESEARCH_LOG.md] Early vs confirmation entries after SPY <= -3.5% days
    (23 events 1997-2025). Confirmation's better mean is carried by 2008-09/2020-02. Ex-crash every rule costs return. First
    contango = no confirmation (median -1.0% ret, no DD help). Credit holding worse both sides. VIX<22 / F(contango+VIX<22+
    HYG5d>=0) = insurance: ~+6-9pp less MAE for ~2-4.5% return, fires ~half the time. RSI<30-after-shock: DD better in all cuts.
P6. [TESTED 2026-12-02 — REJECTED, see WEEKLY_RESEARCH_LOG.md] QQQ/SPY 10d <= -2 as a heads-up. Live 2.4x reproduces
    (2 clusters), but 1999+ it is mostly coincident (71% of fires on SPY-down days), below base in 2010-17 (9.6% vs 15.6%
    dip3/10d), near-high first fires 11.6% vs 13.9% base, and 2018+ calm fires have HIGHER fwd20 (+2.30 vs +0.83). Waiting
    for QQQ to stop lagging: -0.76 median return, no MAE help. As a STRONG_BUY veto the suppressed fires were winners in
    12/18 2018+ months (mean dragged by 2022-04/2018-11). QQQ+credit variant (V_QC) moved into P8e.
P7. [TESTED 2026-12-05 — inconclusive (live-only); wording PR #10 claude/pr-gex-flip-wording; see WEEKLY_RESEARCH_LOG.md]
    K>=3 first GEX flips (n=16): dip3/10d 26.7% vs 16.9% base, fwd20 +0.06 vs +0.92. From the day-2 close, failed flips
    25.0% dip / MAE10 -3.30 vs held 0.0% / -0.99 (8 vs 8; holds in Apr-Sep and Oct-Nov), but 20d both below base; waiting
    cost +0.67 on held flips. No 2-day rule in compute_signal yet. Re-run research/p7_gex_flip_confirm.py ~Mar 2027;
    pass bar >= 25 flips, failed dip3 >= 2x held in both a rising and falling stretch.
P8. [TESTED 2026-11-28 — (c) PASS, PR claude/pr-strongbuy-rsi40; (a) REJECTED; (b) rejected/untestable; (d) inconclusive;
    see WEEKLY_RESEARCH_LOG.md] STRONG_BUY RSI leg <40: SB 2018+ 88.2%/+3.18 vs 40-50 fires 57.3%/+0.32 (below base);
    RSI<40 beats 40-50 within the same episode 10/11 (SB), 18/22, 18/22, 22/26 (SBX by era). Cost: 13/29 2018+ episodes
    never reach RSI<40 (+1.67 20d) -> BUY_WATCH. Live contradicts on return (+0.98 n=7 vs +1.44 n=10). Re-fires below the
    first fire were the BEST fires (88%/+3.66), so no re-fire veto. Rotation R / R+credit veto: 0-1 historical SB days.
    Follow-up: after merge, track live STRONG_BUY (RSI<40) vs BUY_WATCH-with-RSI 40-50-and-GEX<-10 separately, monthly.
P8e. [TESTED 2026-12-23 — REJECTED as vetoes, see WEEKLY_RESEARCH_LOG.md] Whale-flow vetoes on RSI<40 fires, proxy spliced
    through 2026-12-23 (research/deep_proxy_extend.py). V_OR reverses 2007-09/2010-17 and blocks 52% of 2018+ SBX40 fires; V_C
    reverses; V_RC 2 days ever. V_QC: SBX40 2018+ supp 15 / 33.3% / -1.93 vs kept +1.92 (CI [+0.20, +7.07]) but 2010-17 supp
    5/5 winners (+3.29) and the 2018+ gain since 12-02 is the in-sample Oct-Nov 2026 fires. KEEP LOGGING V_QC (and V_RC) on every
    live STRONG_BUY as a flag; re-test only after >= 5 out-of-sample V_QC-on fires. 0 so far (12-04..12-22 all V_QC off).
P10. [TESTED 2026-12-09 — inconclusive, no code change; see WEEKLY_RESEARCH_LOG.md] DEFENSIVE on the first post-shock
    RSI<30 close: MAE20 -8.36 vs -3.55, P(MAE20<=-5) 75% vs 31% (n=8 vs 13; DEF worse MAE in 4/4 definitions) but fwd60 still
    +4.56 (75% hit); all the extra risk is pre-2010 (2018+ DEF 2/2 winners, live 11-20 +5.57% 10d). Waiting for DEF to clear
    costs ~3% with no median MAE help. Current "don't add in size / retest likely" wording is supported; keep it.
P9. [TESTED 2026-12-12 — REJECTED as proposed, no code change; see WEEKLY_RESEARCH_LOG.md] Tiering stress flags. T4 (regime
    DEFENSIVE) is not a de-risk flag: 2018+ fwd20 +4.08, P(-10%/60d) 5.2% vs 13.8% base; cash-on-T4 2018+ CAGR 12.93->6.09,
    max DD worse. T1 50dMA filter backwards (87% of T1 days already below; above-MA days worse, n=34). Confirmed the current
    rule: T2 "no adds until contango" halves MAE (2007+ -5.42 -> -2.71) for ~0 return (+1.90 -> +1.87), all 3 eras.
    T2 50% trim ~free but its DD gain rests on 3 events (2008-09, 2011-07, 2020-02) -> not proposed.
    Hypothesis to re-check ~mid-2027: 2018+ credit/flow flags WITHOUT backwardation came before more downside (fwd20 -0.04
    vs +0.98, P(-10%/60d) 25.6% vs 13.8%, 25 eps, 2022-heavy) while T2/T4 days bounced; in 2007-09 it was the reverse.
P11. [TESTED 2026-12-16 — REJECTED, keep the simple-average RSI; see WEEKLY_RESEARCH_LOG.md] Wilder RSI as the STRONG_BUY gate.
    At matched frequency (SMA<40 = Wilder<43.9) SB 2018+ is worse: 77.6%/+2.69/MAE -2.59 vs 88.2%/+3.18/-2.03; first fires are the
    same day in 13/15 episodes. Raw W<40 is mostly a stricter cut (SMA<35 gives similar numbers). Display labels NOT done: say
    "Wilder" / "simple avg" on the dashboard and show both when the gap is >= 10 pts (wording is in the log entry).
P11b. (new 2026-12-16, from P11) BOTH RSIs low (SMA<40 and Wilder<43.9), hypothesis only. SBX: better than SMA<40 alone on both
    sides in all 3 eras (2018+ +2.32/-2.56 vs +1.81/-2.77), but in SB 2018+ the dropped days won (n=11, 90.9%/+2.20) and live
    disagrees (both -0.56 n=8 vs SMA-only -0.04 n=3). Re-test once the deep log runs through Dec 2026 (or on research/deep_proxy_extended.csv, available since 12-23). Same trip: SMA gate
    switched on by window roll-off (n=34, +0.01 vs +1.31; reverses 2010-17).

## General backlog (from earlier runs)
1. COT (CFTC) positioning as a leading indicator for NQ/ES/gold futures [needs cftc.gov allowlisted]
2. Market breadth (% above 50MA/200MA, A/D) vs composite_score
3. Net liquidity proxy (Fed BS - RRP - TGA, FRED) vs SPY forward returns [needs FRED]
4. Yield curve 2s10s re-steepening as recession signal [needs FRED]
5. VIX term structure (VIX/VIX3M) vs spot VIX [needs VIX3M data; only vix9d is local]
6. Yen carry trade stress (USDJPY + Nikkei)
7. Gold drivers: real yields, GDX/GLD (DXY myth already busted, corr ~0.03)
8. Wire ROC layer (composite_5d_chg, hyg_5d_pct) into regime_analyzer.py as live column — NOT done; 2026-11-01 re-test showed weak lead time (see log); wire as accumulate-only
9. (new) ROC-trigger *conditioned on level*: does c5<=-3 only matter when composite is already <=2 / HYG<79? Raw fires precede positive avg 20d returns, so unconditioned it mixes dips and crashes
10. (new) Bottom/risk-on turn detector: ROC layer was only tested on the downside; test composite_5d_chg >= +4 after drawdown >10% vs 2020-03 and 2025-04 lows (benchmark #2 in mission is untested)
11. (new) Data freshness: macro_history.csv stops 2026-08-17; check why the daily collection stopped before any further live-accumulating work
