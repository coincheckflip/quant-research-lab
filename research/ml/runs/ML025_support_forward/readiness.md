# ML025 data readiness check

Checked 2026-10-18 KST by running `support_forward_check.py` against the current local CSV snapshots. There were no complete common SOXX/SOXL regular sessions strictly after 2026-10-16. The script exited with `insufficient_forward_data`; it produced no strategy metrics, no output trade files, and no `experiment_log.csv` row. The 2026-10-16 partial session was excluded by the frozen cutoff. Re-run only after complete post-cutoff data have been collected; if this run produces final metric files, create a fresh run directory for any later evaluation.
