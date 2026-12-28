# Annotator noise (POPQUORN and MHS)

Read `summary.md`: where the annotator ids are, the setup, the tables, and every assumption. `annotator_noise.py` produces `results/`, `../write_summaries.py` turns it into `summary.md`.

| file in `results/` | content |
|---|---|
| `label_check.csv` | check: group labels recomputed from the raw ratings equal the saved ones (0 mismatches) |
| `annotator_bootstrap_per_cell.csv` | one row per model x group cell: kappa, the paper's range (resampling texts) next to the range from resampling annotators, and whether it is still supported |
| `concentration_by_group.csv` | per group: number of annotators and the share of its ratings from its top 1, 3 and 5 annotators |
| `leave_out_top_annotators.csv` | for each supported alignment: kappa and range after removing the group's top 1 and top 3 annotators |
| `settings.csv` | number of replicates, seeds |
