# ML / Deep Learning research track

This is an additive, isolated research track for finding incremental SOXL entry opportunities with machine learning. Existing files, gates, strategy code, and historical logs remain untouched.

## Working rules

- Read `../CLAUDE.md` and the relevant active-track instructions before each experiment. Record any user instruction that supersedes an older dated instruction.
- Treat existing features and backtest code as read-only dependencies. Put all new code, reports, model specifications, and run records under this directory.
- Do not call a judge or runner if it writes to existing `research/` logs. ML runs must write their own new files here.
- No model is a candidate because of accuracy or win rate alone. Evaluate complete simulated trades with the repository's fill, position, exit, and cost assumptions; report baseline and incremental trades separately.
- Use only information available at the decision timestamp. Enter no earlier than the next bar open. Split validation chronologically; keep labels with overlapping future outcome windows out of training.
- Freeze feature definitions, labels, model settings, thresholds, and the pass gate before opening each evaluation period. Log every attempted model, including failures.
- A backtest pass is only a research candidate. It does not authorize live use or changes to the monitor.

## Initial sequence

1. Map the canonical data, feature builders, trade simulator, costs, and current gate without editing them.
2. Reproduce the existing baseline on the chosen time splits.
3. Compare a regularized logistic model and a small tree model on the same candidate events. Predict net trade value, not just direction.
4. Test whether model-selected entries add profitable trades when replayed with the existing position and risk constraints. Compare against a matched random-addition control.
5. Try a small causal TCN only if the simpler models show repeatable out-of-sample signal.
6. Promote only a frozen candidate through the repository's strict gate and then through untouched forward dates.

## Files in this track

- `experiment_log.csv`: append-only index of ML experiments. Never rewrite prior rows.
- `runs/MLNNN_name/`: one new directory per run with immutable configuration, code, metrics, and report.

Raw market data and credentials do not belong in this directory.
