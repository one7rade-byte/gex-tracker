# Final report: the 2026-11-05 event (window 2026-11-05 → 2026-12-04)

Written 2026-12-04 by the scheduled tracker after the window closed. One event; every conclusion below is a single observation, not a validated rule. The checklists and entry rules were fixed on 2026-11-05 and were not changed during the window.

## Outcome in one paragraph
SPY closed the trigger day at **734.40** (−4.4% on the day). It bounced to 759.62 (+3.4%) by 11-11, then fell for seven straight sessions to a closing low of **689.81 on 11-20** (−6.1% below the trigger close, −11.5% from the 10-06 high), 11 sessions after the trigger. It then recovered to 739 (12-01/03) and ended the window at **728.08 (−0.9% vs the trigger close)**, after a −1.5% day on 12-04. The final state is **UNRESOLVED**: the drop neither escalated into a crash nor clearly stabilized. The wider drawdown study (research/drawdown_2026) continues until SPY makes a new high.

Note: the tracker logged a stale row for Thanksgiving (11-26), so its "day 21" is the 20th real trading session.

## Did history call it?
The README split analogs by distance from the 60-day high. On 11-04 SPY was ~1.7% below its high, so this event belonged to the **"from near highs" group (n=6): median further drop −1.7%, worst −5.5%, 1/6 with >5% more downside.** This event's further drop was **−6.1%** (close to close), worse than all six. It fit the README's robustness warning instead: at a −3% threshold the group picks up 2020-02-24 and 2008-06-06, and "roughly 1 in 5 turned into a real decline." Days to the low (11) sat between the near-high (7.5) and already-falling (16.5) medians.
**Lesson:** the near-highs group was too small and too benign to lean on. The further-drop distribution should be read from the larger robustness set.

## Entry rules: early vs confirmation
Entry prices are the 6 pm pull prices recorded by `track_event.py`; returns are to the 12-04 pull (728.86).

| Rule | Type | Fired | Entry | Entry vs trigger close | Return to 12-04 | Worst after entry |
|---|---|---|---|---|---|---|
| A trigger-day close | early | 11-05 | 734.40 | 0.00% | −0.75% | −5.99% |
| G −5% from high | early | 11-05 | 734.40 | 0.00% | −0.75% | −5.99% |
| B first contango | confirmation | 11-09 | 753.01 | +2.53% | −3.21% | −8.31% |
| C first VIX < 22 | confirmation | 11-09 | 753.01 | +2.53% | −3.21% | −8.31% |
| F first STABILIZING | confirmation | 11-09 | 753.01 | +2.53% | −3.21% | −8.31% |
| D first GEX > 0 | confirmation | 11-11 | 759.62 | +3.43% | −4.05% | −9.11% |
| E first close above zero gamma | confirmation | 11-11 | 759.62 | +3.43% | −4.05% | −9.11% |
| H −10% from high | deeper level | 11-20 | 690.43 | −5.99% | +5.57% | 0.00% |
| I RSI < 30 | deeper level | 11-20 | 690.43 | −5.99% | +5.57% | 0.00% |

### Cost of waiting vs pain avoided
- **Cost of waiting (confirmation rules B–F vs A):** they bought **2.5–3.4% higher** than the trigger-day close.
- **Pain avoided:** **none; it was negative.** The confirmation entries went on to a worst of −8.3% to −9.1%, versus −6.0% for the trigger-day entry. Waiting cost 2.5–3.4 points of entry price *and* added 2.3–3.1 points of drawdown. All five confirmation signals fired inside the 11-09 → 11-11 relief bounce, which then failed.
- **The deeper-level rules (H, I) were the best entries,** 6% under the trigger close with no further closing drawdown. They are conditional, though: they fill only if the drop deepens. In 5 of the 6 near-high analogs the drop stopped within −5.5%, and H/I would not have filled.
- **Ranking for this event:** H = I > A = G > B = C = F > D = E. The fast "all clear" signals (contango, VIX < 22, GEX > 0, above zero gamma) were the worst add rules.

## How the checklists behaved
| State | Dates | What it meant this time |
|---|---|---|
| UNRESOLVED | 11-06, 11-13 → 11-18, 11-27, 12-03 → 12-04 | Most common state (window ended in it). |
| STABILIZING | 11-09 → 11-11 (first), 11-30 → 12-02 (second) | The first episode was a **false all clear**: SPY fell 9.2% from the 11-11 close to the 11-20 low. The second episode (entries 733–739) ended −0.7% to −1.5% by 12-04; the low held. |
| ESCALATING | 11-19 → 11-26 | Fired at 716.33, **one session before the closing low**, and peaked at 4/6. It marked the selling climax, not the start of a crash. |

- **Escalation never passed 4/6.** `credit_breaking` (true HYG 5d ≤ −1.5%) never fired; the worst was −1.01% on 11-16. `deep_neg_gex_3d_vix25` never fired. The items that did fire (below trigger close, below 200MA, backwardation 3d, QQQ new low) are price and volatility readings that confirm a drop already under way.
- **Credit was the separator.** The checklist's crash path needs credit to break. It didn't: broad HY credit stayed calm, while AI-specific credit (Oracle and CoreWeave CDS, CoreWeave bonds) worsened all window. The HYG-based check can't see a sector credit problem.
- **Stabilization needs time as well as gauges.** The first STABILIZING read came 2 sessions after the trigger and failed. The second came 6 sessions after the low and has held so far. A rule requiring STABILIZING to persist several sessions *after* a new low would have skipped the first episode. That's an untested idea, not a result.

## Pre-trigger signs, re-checked after the fact
- **QQQ breaking while SPY held** (Oct 21 → Nov 4) was the best lead: the drop was led by QQQ and semis throughout (QQQ −19.9% at the low vs SPY −11.5%).
- **SKEW high with low VIX:** came before the trigger. SKEW stayed 150–155 through the window, so it had no timing value afterwards.
- **One-day positive GEX flip inside a negative stretch is not an all clear:** confirmed twice (11-04, then 11-11), and the 12-01/02 positive readings turned to −0.68B (12-03) and −11.5B (12-04) before a −1.5% day.
- **VIX9D/VIX > 1 and backwardation:** coincident, as the README said. Backwardation lasted 11-17 → 11-26 and cleared on 11-27, four sessions after the low.
- **The 11-05 HYG warning was a data bug** (stale macro_history). Fixed on main (a8606d1).

## What actually drove it (from research/drawdown_2026/CAUSE_LOG.md)
A financing-and-rates squeeze on AI leaders: 10y yields above 5%, a December Fed hike priced near 100%, about $70B of hyperscaler bonds at wider spreads, and record CDS at Oracle and CoreWeave. On top of that came a governance shock at the leader: Nvidia's CEO left 11-12 and was reinstated 11-23, there was a reported SEC accounting examination, export-smuggling hearings, and on 12-04 a reported 10-Q delay. Demand data held until 12-04, when the WSJ reported OpenAI's revenue running ~20% below plan. The midterm/permits story cited on 11-05 was not named as a driver in any later daily entry.

## Caveats
- One event, 20 sessions, overlapping signals; nothing here is statistically meaningful.
- Pull prices (6 pm) differ slightly from closes (e.g., 690.43 vs 689.81 at the low).
- The window ended mid-cycle. Rules that look good now (H, I) could look worse if the 11-20 low breaks. The drawdown study's final report will re-score them at the new high.

## Candidates for backtesting (not adopted)
1. Treat confirmation-style add signals (first contango, VIX < 22, GEX > 0) as **non-entries** for N sessions after a ≥3.5% shock unless a new low has formed first.
2. Require STABILIZING to follow a post-trigger low by ≥5 sessions.
3. Add a sector-credit check (AI issuer CDS or bond prices) alongside true HYG 5d, since broad HY never broke while AI credit did.
4. Re-estimate the near-high analog group with a larger set (−3% threshold or QQQ-led drops) before quoting its median.
