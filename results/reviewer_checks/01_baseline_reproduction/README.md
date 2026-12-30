# Step 1: reproduce the paper's baseline

`reproduce_baseline.py` recomputes the default-prompt kappa of every model x group cell (kappa, 95% range from 1,000 resamples of the polarizers with seed 42) from the saved polarizers and model labels,
and compares it with the paper's saved table (`../../kappa/default/kappa_by_group.csv`). It exits with an error if anything differs.

| file | content |
|---|---|
| `polarizer_coverage.csv` | per dataset: polarizer rows with at least 10 per group, rows used (all four models rated the text; Kumar: only the 342-row sample), distinct texts |
| `baseline_check.csv` | the comparison: cells recomputed vs saved, largest difference in kappa and in both ends of the range (0.0), supported count (23 = 23) |
| `baseline_cells_recomputed.csv` | the recomputed cells (dataset, model, characteristic, group, number of texts, kappa, range, supported) |
