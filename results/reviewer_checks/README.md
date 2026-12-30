# Reviewer checks: how stable are the supported alignments?

A reviewer asked two questions about the paper's main result, the **23 supported default-prompt alignments** (a model agrees with an annotator group better than chance, 95% bootstrap range above 0):
POPQUORN 6, Kumar 17, Attitudes 0, MHS 0.

1. **Do they replicate on different texts?** Split the texts in two halves, recompute kappa in each half, compare. -> `02_split_half_replication/`
2. **Are they driven by a few annotators, or by annotator noise?** Resample the annotators, and remove the most active ones. -> `03_annotator_noise/`

Nothing here queries a model or reads a key. Everything is computed from the saved results (the polarizers in `../min_threshold/polarizers.csv`, the default-prompt ratings in `../<dataset>/baseline/`) and, for part 3, the raw rating files in `datasets/`.
For Kumar only the 342-polarizer sample that was given to the models is used.

| folder | what it does | read first |
|---|---|---|
| `01_baseline_reproduction/` | recomputes the paper's default-prompt kappas and ranges and checks that they equal the saved ones (176 of 176 cells, 23 supported). The other two parts are only valid because this passes; it stops with an error otherwise | `baseline_check.csv` |
| `02_split_half_replication/` | 1,000 random splits of the texts into two halves; kappa per half | `summary.md` |
| `03_annotator_noise/` | annotator-level bootstrap (1,000 replicates) and leave-out of the top annotators, POPQUORN and MHS only (the only datasets with annotator ids) | `summary.md` |
| `04_new_models/` | two newer models (GPT-5.4, Gem-3.5) labeled with the default and the prompt invariance prompt on the same texts: the labels, the tables and agreement figures in the paper's format, the supported alignments and the comparison with their older family member | `README.md` |
| `checks_common.py` | shared code: loads the polarizers and labels, recomputes the paper's kappa and bootstrap with the package's own functions | |
| `write_summaries.py` | writes the two `summary.md` files from the csv tables (no computation) | |

## Reproduce (from the repository root, about 1 minute in total)
```
py new_results/reviewer_checks/01_baseline_reproduction/reproduce_baseline.py
py new_results/reviewer_checks/02_split_half_replication/split_half_replication.py
py new_results/reviewer_checks/03_annotator_noise/annotator_noise.py
py new_results/reviewer_checks/write_summaries.py
```
Seeds are fixed and written in each `summary.md` and in `results/settings.csv`.

## Key numbers
- Supported alignments keep the sign of kappa in both halves in 97.4% of the splits (the non-supported cells: 42.5%).
- With annotators resampled, 5 of the 6 supported POPQUORN alignments stay supported (MHS has none); removing the top 1 or 3 annotators of a group never changes a sign, support holds in 11 of 12 cases.
