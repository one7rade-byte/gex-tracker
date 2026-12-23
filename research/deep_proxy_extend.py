"""
Extend the deep-history proxy inputs past deep_history_backtest_log.csv's last row
(2026-08-21) using local live files, so STRONG_BUY-proxy research (P8e, P11b, P12)
can include the Sep-Dec 2026 fires without waiting for deep_history_backtest.yml.

Splice rule (validated on the 2026-03-30..2026-08-21 overlap, 97 days; printed below):
  spy_close, vix   <- flow_history.csv (Yahoo daily closes; identical to the deep log on overlap)
  skew             <- regime_log.csv skew  (identical on overlap, 96/96 non-null days)
  composite_score  <- regime_log.csv composite_score (live regime_analyzer; corr 0.995 with the
                      deep composite on overlap, median diff 0, max |diff| 1.0, composite>=1
                      agreement 100%)
Only dates present in flow_history.csv after 2026-08-21 are appended. Deep rows are untouched.
Output: research/deep_proxy_extended.csv (date, spy_close, vix, skew, composite_score, src)

Run from repo root: python3 research/deep_proxy_extend.py
"""
import pandas as pd

d = pd.read_csv("deep_history_backtest_log.csv", parse_dates=["date"])
f = pd.read_csv("flow_history.csv", parse_dates=["date"])
r = pd.read_csv("regime_log.csv", parse_dates=["date"]).drop_duplicates("date", keep="last")

# ---- overlap validation
ov = d.merge(f[["date", "spy", "vix"]].rename(columns={"vix": "vix_f"}), on="date") \
      .merge(r[["date", "skew", "composite_score"]].rename(columns={"skew": "skew_r", "composite_score": "comp_r"}), on="date")
print(f"overlap days {len(ov)}  ({ov.date.min().date()}..{ov.date.max().date()})")
print(f"  max |spy diff| {(ov.spy_close / ov.spy - 1).abs().max():.2e}   max |vix diff| {(ov.vix - ov.vix_f).abs().max():.2e}")
print(f"  skew max |diff| {(ov['skew'] - ov.skew_r).abs().max():.2f}")
dc = ov.composite_score - ov.comp_r
print(f"  composite corr {ov.composite_score.corr(ov.comp_r):.4f} median diff {dc.median():+.2f} max|diff| {dc.abs().max():.2f} "
      f"agree(>=1) {((ov.composite_score >= 1) == (ov.comp_r >= 1)).mean() * 100:.1f}%")

last = d.date.max()
add = f[f.date > last][["date", "spy", "vix"]].rename(columns={"spy": "spy_close"}) \
       .merge(r[["date", "skew", "composite_score"]], on="date", how="left")
add["src"] = "live_splice"
base = d[["date", "spy_close", "vix", "skew", "composite_score"]].copy()
base["src"] = "deep"
out = pd.concat([base, add], ignore_index=True).sort_values("date")
miss = add[add[["skew", "composite_score"]].isna().any(axis=1)]
print(f"appended {len(add)} rows {add.date.min().date()}..{add.date.max().date()}; rows missing skew/composite: {len(miss)}")
out.to_csv("research/deep_proxy_extended.csv", index=False)
