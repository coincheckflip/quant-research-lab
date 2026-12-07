# ML002 — user call patterns and one-way move follow-up

Status: exploratory, frozen before this run. This audit uses the SOXL 1-minute history and the user's provided call log as hypothesis sources. It does not modify the call log, the existing harness, strategy files, or prior research records.

## Question

Can the user's repeated-support / triple-bottom observation be translated into a useful SOXL long-entry rule, and what do the existing one-way entry/exit experiments say about holding through a large move?

## Fixed rule family

Use SOXL 5-minute bars for the user's SOXL-chart pattern. Long only. A signal bar must be between 10:00 and 14:30 ET. On the current bar, at least three distinct lows in the current-plus-previous-36-bar window must be within a fixed tolerance of the window low. Distinct touches must be at least three bars apart, and each interval between touches must rebound at least 0.5% above the window low. The current bar must be a touch. Compare tolerance values 0.2%, 0.4%, and 0.6%; all other settings remain fixed.

Enter at the next available 1-minute open. Initial stop is 0.2% below the detected support low. Risk distance is clamped to 1.0%–2.5%; wider or wrong-side stops are rejected. Target is +3%, maximum hold 120 minutes, flat by 15:55 ET, one position at a time and at most two entries per session. Round-trip cost is 0.08%; stop wins same-minute stop/target collisions. No future fill or future-bar information is used for the signal.

## Fixed delayed-confirmation family

Use the same 0.4% support-touch zone, three touches, three-bar minimum spacing, 0.5% inter-touch rebound, support stop and execution assumptions. Unlike the first family, the entry signal is a later completed bullish 5-minute bar, not the third low-touch bar: within six completed 5-minute bars after the last touch, close must be above support by at least 0.5%, 1.0%, or 1.5%. Enter at the next available 1-minute open. These three thresholds are frozen from the motivating case's observed roughly 1.6% recovery from support to the user's entry. A trade still uses +3% target and 120-minute maximum hold so entry changes are isolated.

## Fixed touch-spacing family

The provided chart suggests touches may be as close as consecutive 5-minute bars. Keep the delayed confirmation fixed at +1.0% above support and vary only minimum separation between distinct support touches: one, two, or three 5-minute bars (5, 10, or 15 minutes). All other support, stop, target, time, cost, and portfolio settings remain the same.

## Fixed local-window family

The motivating touches are described as occurring during KST 01:00–02:00, while the earlier 36-bar (three-hour) support window included a much older session low and therefore failed to recognize the local 101-area base. Keep touch tolerance 0.4%, one-bar spacing, 0.5% rebound, +1.0% bullish-close confirmation, and all execution rules fixed. Compare only local support windows of 12, 18, and 24 completed 5-minute bars (60, 90, and 120 minutes).

## Evaluation and interpretation

The three tolerance values are fixed a priori from the user's described support-zone pattern and the previous 0.4% experiment. Report older history (2024-10-01–2025-09-19), development history (2025-10-01–2026-06-30), fixed hold (2026-07-01–2026-09-22), the combined historical D interval, and newer dates (2026-09-23 onward) separately. The newer call event is an illustration, not untouched validation, because the user selected it as the motivating example.

This is not a model promotion or live recommendation. Existing EYE reports are referenced for prior threshold, context-filter, and exit-family tests; no old artifact is rewritten. The 0.08% replay here is isolated from the legacy harness, whose registered cost is 0.15%.
