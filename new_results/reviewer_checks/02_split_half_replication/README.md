# Split-half replication

Read `summary.md`: the setup, the tables, and every assumption. `split_half_replication.py` produces `results/`, `../write_summaries.py` turns it into `summary.md`.

| file in `results/` | content |
|---|---|
| `kappa_halves_per_cell.csv` | one row per model x group cell: the paper's kappa and range, the mean kappa in half A and in half B over the 1,000 splits, the share of splits with the same sign / above zero in both halves, and a flag when a half has fewer than 5 polarizers |
| `half_correlation_by_dataset.csv` | correlation of kappa between the two halves over all cells of a dataset, averaged over the splits |
| `sign_agreement_supported_vs_not.csv` | the same sign shares, supported cells vs not supported cells, per dataset |
| `supported_again_per_cell.csv`, `supported_again_by_dataset.csv` | secondary: in how many halves a supported alignment is supported again (200 bootstrap resamples per half) |
| `settings.csv` | number of splits, seeds |
