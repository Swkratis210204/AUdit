# full: the four original models on the Detox sample (195 comments, 201 polarizer rows)
Run: `py -I run_queries.py` (queries; `--dry` checks without any call), then `py -I build_tables.py` (analysis, no call). Logs: run_queries_log.txt.
Default prompt: 170 comments queried here, the 25 pilot comments reused from ../pilot (settings and prompt checked identical). Prompt invariance: one call per sample row, groups in a random order (seed 0), 200 first max tokens as in the main runs.
Kappa: 1,000 bootstrap resamples of the polarizers, seed 42 (the paper's); toxic = score >= 3; group labels from ../sample/sample.csv.
Mistral: stopped by the 1,100-call cap after 114 of 201 invariance rows (277 rate-limit errors), so it is not in the invariance tables or the change tables.

## Files
- run_queries.py, build_tables.py: the two scripts.  api_calls_log.csv: one row per API call (model, prompt, seconds, status, scrubbed error; no text).  failures_log.csv: each failure after retries.  model_status.csv, wall_time_this_session.csv: end state and wall time of the run.
- raw/detox/baseline, raw/detox/scd: raw replies (jsonl) and parsed scores per model (these contain the comment texts); raw/run_log.csv: seconds per pass.
- tables/query_statistics.csv: per model and prompt: calls, unreadable replies, retries, API and rate-limit errors, active query seconds, wall seconds.
- tables/kappa_by_group_both_prompts.csv: kappa, sd, 95% range, supported, sign, constant model, toxic shares for every model, group and prompt.
- tables/table_default_kappa_by_group.csv, tables/table_invariance_kappa_by_group.csv: the same, one prompt each.
- tables/table_default_layout_*.tex, tables/table_invariance_layout_*.tex: the paper's table layout (paper/scripts/make_tables.py); paper_colouring = its rule (supported or |kappa|>=0.4), supported_only_colouring = supported cells only.
- tables/toxic_share_mean_over_groups.csv: share of polarizers each model labels toxic, averaged over the groups.  tables/n_per_group.csv: polarizers per group.
- tables/table_change_invariance_minus_default.csv: change in kappa (invariance minus default) per model and group with its bootstrap range.  table_change_summary.csv: cells, mean change, up, down, supported.  table_supported_changes.csv: the supported changes.
- tables/supported_alignments_per_model.csv: supported alignments and misalignments per model and prompt.  supported_cells_list.csv: those cells.
