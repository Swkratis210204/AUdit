# detox_check: feasibility of AUdit on Wikipedia Detox (read-only, no model or API call)
Run: `py -I run_check.py` (tables 1-4, about 6 min) and `py -I run_permutation.py` (table 5). Logs: run_log.txt, perm_log.txt.
rating = 3 - toxicity_score (1-5); toxic = rating >= 4 (toxicity_score < 0); neutral is civil. polaudit is imported unchanged
(Unimodality / run_dataset / shuffling_robustness); `common.py` holds the loading and the group definitions.
Each characteristic is cleaned on its own (ratings in excluded categories removed for that characteristic only), via a one-dimension DatasetSpec,
min 4 ratings per comment before cleaning, min_ratings 2, min_groups 2, min 10 polarizers per group.
Table 2 (detection) uses all ratings of a comment; the "triggers" of table 3a are the comments polarized on the ratings kept for that characteristic.
Table 5: compute_null() itself fails here (its D-vs-N gap bootstrap needs both a D and an N characteristic in one dataset), so its per-characteristic part
is repeated with the same functions (_null_one, _poisson_binomial); observed counts equal table 3a. The gap bootstrap is not run.
Note: run_check.py was patched (table4b duplicate column, table1c label text) after its run; the two CSVs were fixed in the same way, not rerun.
