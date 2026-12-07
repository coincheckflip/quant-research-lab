# ML001 — Repository map (read-only audit)

Audit date: 2026-10-17 (Asia/Seoul)  
Starting commit: `8bc375778efc18e3b89530cb09941a122751b9d9` (`main`)  
Scope: locate the current data, feature, simulator, cost, baseline and validation definitions before any ML experiment.

## User decisions recorded 2026-10-17

- Primary round-trip cost for ML001: **0.08%**.
- Compute signal features on **SOXX**; evaluate resulting trading outcomes on the target SOXL execution series.
- Do not impose an arbitrary daily entry-count cap at this stage. Multiple sequential entries per session are allowed when the account is flat; positions must not overlap. Report actual trade counts and exposure.
- The first fill-mechanics backtest selected a **SOXL limit at the completed SOXX-signal 5-minute bar's SOXL close, valid 5 minutes** as the provisional primary execution case; keep next-minute market open as a mandatory comparator. The repository fee schedule implies 0.08% for maker-limit entry + taker exit and 0.12% for taker market entry + taker exit. A common 0.08% comparison is retained to isolate fill mechanics.

## Worktree state

At audit start, `git status --short --untracked-files=all` showed `main...origin/main` and three pre-existing untracked files: `research/ml/README.md`, `research/ml/experiment_log.csv`, and `research/ml/setup_log.md`. No tracked modifications were reported. Those three files were read only and are not part of this audit's changes. This map is the only file added for this task. No model, harness, monitor, or judge was run.

## Source of truth map

| Concern | Current definition | Notes for ML001 |
|---|---|---|
| Raw bars | `toss_data/soxl_lab/SOXX_1m.csv` (signal/features); `SOXL_1m.csv` (target execution) | CSV columns are `ts_utc,timestamp,open,high,low,close,volume`. Source comment says `ts_utc` labels the bar end; loaders shift back one minute to bar start. SOXL data begins 2024-10-03 and both files currently end during the partial 2026-10-16 ET session, not a complete new-date sample. |
| Canonical historical loader / baseline | `soxl_monitor.py`: `load_days`, `rth_bars`/`rth_5m`, `vwap_series`, `pull_at`, `stop_dist`, `track`, `run_days` | `research/harness.py` imports this module and calls `M.load_days` for the 1-minute regular-session data. `H.baseline()` replays monitor `run_days`; `H.base_trades()` independently materializes ② entries/exits for trade overlap and comparator calculations. |
| Active EYE features | `research/eye/eye_lib.py`: `Context`, `feats`, `exit_feats`, `stop_price`, `track_eye`; dictionary definitions in `research/eye/EYE_FEATURES.md` | Features are formed from completed 5-minute bars through the decision bar plus prior-day context. `track_eye` enters at the following 1-minute open. Treat these as read-only. |
| Other feature / simulation library | `research/lib_ta.py`: indicator/level helpers and `trade`; `research/tools/own_lab.py`: `load`, `profiles`, signal functions and `trade` | `own_lab.load()` also corrects the end-stamped bar time by one minute, filters regular hours and builds 5-minute bars. `profiles()` uses the previous 20 sessions at the same time-of-day. `lib_ta.trade()` accepts only information available at the signal time, enters at a 1-minute open, and returns R-normalized trades. `own_lab.py` writes to existing `research/dd/` and `research/reports/`; do not run it for ML work. |
| Actual-market execution assumptions | `research/lib_h.py`: `trade_limit`, `R_at_cost`, account simulators | `lib_h` documents maker-limit entry (0.02%) + taker exit (0.06%) = 0.08%; taker market entry + taker exit implies 0.12% from the same schedule. The fill comparison selected a signal-bar-close limit with 5-minute expiry provisionally and retains next-minute market open as comparator. Since OHLC touch does not model queue position, retain a common-fee comparison and report the fee-aware case separately. |
| Existing strict gate / metrics | `research/harness.py`: `metrics`, `base_trades`, `_judge_d`, `judge_e`, `judge_f`, `judge_h`; active-track instructions in `research/eye/EYE_LOOP.md` | The currently active EYE procedure explicitly uses D: full-period trades ≥1.3× ② (documented threshold ≥114), total R ≥ ② (+25.9R), win rate ≥50%, mean R >0, positive mean after 0.30% cost, and max drawdown ≥−8R. `harness.py` currently sets `COST=0.0015` (0.15%) and uses that in ② and D. Its judge functions append to `research/runs*.jsonl`; ML must not call them. |
| New-date forward checks | `research/scoreboard.py`, `research/scoreboard_list.txt`; `research/forward.py` | Scoreboard is documented read-only for 2026-09-23 onward. The separate forward tool picks an already-qualified E candidate and records a 15-trading-day test; its threshold is ≥8 trades, mean R >0, and total R greater than ② on the same dates. `forward.py pick/show` can write `research/finalist.json`, so do not call it for ML001. |
| Chronological model precedent | `research/lib_wf.py`: monthly walk-forward selector/model helpers | Existing F-track design trains monthly using only prior months; its OOS period is 2025-04-01–2026-09-22, with all earlier data for initial training. This is a useful leakage-control pattern, not an ML-specific pass gate. |

## Existing results (context, not ML results)

- The repository records no ML model run yet; `research/ml/experiment_log.csv` contains only its header and `setup_log.md` says no experiment has been run.
- Existing benchmark context in `harness.py`: ② has +25.9R over the D full period, with −5.2R maximum drawdown. The D threshold of at least 114 trades corresponds to 1.3× the documented ② count.
- Existing strategy research is not uniform evidence of an ML edge. The active EYE queue reports many failed entry/filter variants; a notable near-baseline result is y036 (touch tolerance 0.6%), marked 6/6 D checks and +0.32R for its added trades. y044/y045 are listed for observation; y045 reports 90 full-period trades, +27.2R and 92 old-period trades, +15.5R. These are hand-built strategy results, not ML baselines.
- Weak y074/y075 context filters are explicitly described as weak observations (permutation p≈0.09–0.10). Their 2026-09-23–2026-10-15 dates had already been seen; the queue says their genuinely forward observation begins 2026-10-16 ET.

## Validation periods: keep their roles separate

| Role | Dates | Interpretation |
|---|---|---|
| Initial historical training available | 2024-10-03 onward (recorded files start 2024-10-03; the walk-forward helper's nominal start is 2024-10-01) | Warm-up/training only; do not present as out-of-sample evidence. |
| Existing research search (`disc`) | 2025-10-01–2026-06-30 | Already used to develop rules; training/model and threshold selection only. |
| Existing hold (`hold`) | 2026-07-01–2026-09-22 | One-time confirmation in the existing harness design, but this interval has already been used by repository research. It is not untouched for a new ML effort. |
| Existing D/E strict-gate full period | 2025-10-01–2026-09-22 | Combines disc and hold for the repository's current strict candidate gate; not a fresh test for ML. |
| Existing F walk-forward OOS | 2025-04-01–2026-09-22 | Monthly past-only selection/training precedent; historical and already observed by research. |
| Previously exposed “new” dates | 2026-09-23–2026-10-15 | Available for diagnostics/replication only. Existing queue explicitly says part of this interval was seen after strategy creation. |
| Prospective forward | after 2026-10-16 ET, using complete newly collected sessions only | Best untouched ML forward period from the current state. At audit time the newest CSV rows are only through about 11:07 ET on 2026-10-16, so that session is incomplete in the stored file and must not be treated as a complete test day. Freeze the model, features, thresholds and gate before opening this period. |

## ML001 first baseline recommendation

First reproduce **②, the existing VWAP pullback/rebound benchmark**, before fitting any model. Compute signal/features from SOXX; evaluate the resulting SOXL target execution. Use `H.base_trades(period)`/the monitor's baseline logic as the behavioral reference. For ML candidate events, provisionally use the tested signal-bar-close limit with 5-minute expiry and retain next-minute market open as the comparator. Keep baseline trades separate from any later model-added trades. Then evaluate model-selected incremental entries only when the account is flat, using the frozen risk/exit and fill assumptions plus a matched random-addition control, as prescribed by `research/ml/README.md`. Allow multiple sequential entries on a day and report resulting frequency; do not add a daily cap at this stage.

For historical comparison, report the repository D full window and its `disc`/`hold` components separately; do not describe them as unseen ML validation. Use a chronological past-only monthly replay in the spirit of `lib_wf.py` for model development, and reserve complete sessions after the frozen date as prospective forward evidence. The ② reproduction itself is a benchmark check, not a training-label shortcut and not a pass result.

## Questions to resolve before ML001 evaluation is locked

1. **Gate for an incremental strategy:** D is the active EYE gate for replacing/improving ②; H is the documented actual 0.08% order/fill path. The ML README requires separate baseline and added-trade reporting but does not yet define a standalone numeric ML promotion gate. Freeze how D's count/total thresholds translate to an incremental, non-overlapping strategy before model selection. The user has not requested a daily trade cap; report observed frequency without imposing one.

## Audit boundary

No dataset, existing source code, harness, experiment log, setup log, research state, queue, scoreboard, or historical run record was changed. The fill-comparison code and results are isolated under `research/ml/runs/ML001_fill_execution/`; no ML model was trained and no existing judge or runner was called.
