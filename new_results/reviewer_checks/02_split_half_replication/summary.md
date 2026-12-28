# Split-half replication of the default-prompt alignments

Saved results only, no API call, no environment variable or key read. Script: `split_half_replication.py` (shared code: `../checks_common.py`). CSVs are in `results/`.

## Setup
- Baseline: default prompt, 4 models (ChatGPT, DeepSeek, Gemini, Mistral), minimum 10 polarizers per group, the paper's polarizers (Attitudes 51, POPQUORN 183, MHS 105, Kumar 342-row sample), group label = majority, mean rating as tie-break, toxic = rating >= 3.
- Baseline reproduced before anything else (`../01_baseline_reproduction/baseline_check.csv`): 176 of 176 cells equal the saved ones (kappa and both ends of the range, differences 0.0); **23 supported default alignments: POPQUORN 6, Kumar 17, Attitudes 0, MHS 0**.
- Splits: by TEXT (`item_id`). The distinct texts of a dataset are shuffled and cut into two halves of equal size; both polarizer rows of a text (one per characteristic) go to the same half, so a text is never in both halves.
  Kumar: the 340 distinct texts of the 342-row sample (never the full dataset). With an odd number of texts (Attitudes 41, MHS 95) one random text is left out of that split.
- **1,000 splits**, seed 42 (`numpy.random.default_rng(42)`, one generator per dataset). In each half kappa is recomputed per model x group on that half's polarizer rows: the point estimate, no bootstrap.
- Secondary: **200 bootstrap resamples per half** (seed 43), only for the 23 supported cells.

| dataset | polarizer rows | distinct texts | texts per half | cells (model x group) | supported in the paper |
|---|---|---|---|---|---|
| attitudes | 51 | 41 | 20 | 40 | 0 |
| popquorn | 183 | 154 | 77 | 56 | 6 |
| mhs | 105 | 95 | 47 | 28 | 0 |
| kumar | 342 | 340 | 170 | 52 | 17 |

## 1. Correlation of kappa between half A and half B (all cells), averaged over the 1,000 splits
Per split the Pearson correlation of the cells' kappas in A and in B is computed (cells where a half has no kappa are skipped), then averaged over splits.
| dataset | cells | splits_with_a_correlation | mean_pearson | pearson_p2.5 | pearson_p97.5 | mean_spearman |
|---|---|---|---|---|---|---|
| attitudes | 40 | 1000 | 0.113 | -0.102 | 0.286 | 0.130 |
| popquorn | 56 | 1000 | 0.319 | -0.115 | 0.600 | 0.170 |
| mhs | 28 | 998 | 0.029 | -0.388 | 0.448 | 0.009 |
| kumar | 52 | 1000 | 0.252 | -0.102 | 0.533 | 0.292 |

The correlation is low to moderate. Many cells are near zero in the full data, and such cells have no stable ordering between halves; the supported cells are the stable ones (next table).

## 2 and 3. Sign agreement: supported cells vs the others
Per cell the share of the 1,000 splits in which kappa has the same sign in both halves, and in which it is above zero in both (a kappa of exactly 0 counts as no sign); the table averages over the cells.
Attitudes and MHS have no supported cells, so only the comparison rows exist there. The 'not supported' rows are the paper's cells whose 95% range includes 0.
| dataset | cells of | cells | same sign in both halves | kappa > 0 in both halves | kappa < 0 in both | worst cell, same sign | cells with a half < 5 polarizers |
|---|---|---|---|---|---|---|---|
| attitudes | not supported (paper) | 40.0 | 0.338 | 0.089 | 0.093 | 0.018 | 40.0 |
| kumar | not supported (paper) | 35.0 | 0.476 | 0.364 | 0.111 | 0.076 | 0.0 |
| kumar | supported (paper) | 17.0 | 0.970 | 0.970 | 0.0 | 0.937 | 0.0 |
| mhs | not supported (paper) | 28.0 | 0.366 | 0.063 | 0.046 | 0.001 | 8.0 |
| popquorn | not supported (paper) | 50.0 | 0.491 | 0.385 | 0.091 | 0.012 | 32.0 |
| popquorn | supported (paper) | 6.0 | 0.986 | 0.986 | 0.0 | 0.954 | 0.0 |
| all datasets | not supported (paper) | 153.0 | 0.425 | 0.244 | 0.088 | 0.001 | 80.0 |
| all datasets | supported (paper) | 23.0 | 0.974 | 0.974 | 0.0 | 0.937 | 0.0 |

Reading: the 23 supported alignments keep their sign in both halves in 97.4% of the splits on average (worst single cell 93.7%) and are above zero in both halves in 97.4% (for these cells the two shares coincide: kappa is never negative in both halves).
Non-supported cells agree in sign in 42.5% of the splits on average (chance level for independent signs is 50%, and many of these cells have kappa 0 in a half, which counts as disagreement),
above zero in both halves in 24.4%.

Caveat for the comparison rows: in Attitudes (all 40 cells), POPQUORN (32 of 50) and MHS (8 of 28) a half has fewer than 5 polarizers for the group in at least one split (flag `flag_half_lt5` in `kappa_halves_per_cell.csv`), so those rows are noisy by construction.
The same non-supported cells split by the flag (`flag_half_lt5` True = a half had fewer than 5 polarizers in at least one split; False = never). The unflagged rows are the fairer comparison with the supported cells:

| dataset | flag_half_lt5 | share_same_sign | share_above_zero_both |
|---|---|---|---|
| attitudes | True | 0.338 | 0.089 |
| kumar | False | 0.476 | 0.364 |
| mhs | False | 0.305 | 0.088 |
| mhs | True | 0.516 | 0.0 |
| popquorn | False | 0.669 | 0.657 |
| popquorn | True | 0.391 | 0.233 |

No supported cell is flagged: in none of the 1,000 splits does a half have fewer than 5 polarizers for them (the smallest count seen is in `min_n_half`).

## Secondary: is a supported alignment supported again inside a half? (200 bootstrap resamples per half)
**A half has half the texts, so a wider range and lower support are expected. The main outcome is the sign and the point estimate (tables above), not this.**
Per supported cell: share of the 2 x 1,000 halves whose 95% range (200 resamples of the half's polarizers) excludes 0, and share of splits in which both halves are supported.
| dataset | halves supported again | ... with the full-data sign | both halves supported |
|---|---|---|---|
| kumar | 0.412 | 0.412 | 0.071 |
| popquorn | 0.526 | 0.526 | 0.212 |

Per cell: `supported_again_per_cell.csv`. Examples: POPQUORN Gemini x Employed (kappa 0.48, 52 polarizers) is supported again in 85.5% of the halves, Kumar Gemini x gen z in 72.4%, the weakest supported cells (kappa 0.14 to 0.21, range just above 0) in 23% to 32%.
When a half is supported again it has the sign of the full data in all but a handful of cases (columns 'halves supported again' vs 'with the full-data sign').

## Assumptions
1. The polarizer set (text x characteristic rows, group labels per row) is the paper's, with the saved group labels (`new_results/min_threshold/polarizers.csv`, minimum 10); the labels are NOT recomputed inside a half (a polarizer keeps its full-data label). Only which polarizers enter kappa changes.
2. The minimum of 10 polarizers per group is applied on the full data (the paper's polarizer set), not again inside a half; that is why cells with fewer than 5 polarizers in a half are flagged instead of removed.
3. A row is used when all four models rated the text (as in the paper's kappa); Kumar: only the rows given to the models (342).
4. Kappa of a model constant on a half's polarizers is 0 (the package's rule); a half with no polarizer of the group gives no kappa and the cell is skipped in that split for the statistics that need both halves (`splits_defined`).
5. 'Same sign' compares `numpy.sign`, so 0 vs positive is a disagreement; 'above zero in both' needs strictly > 0 in both.
6. The correlation uses all cells of a dataset (model x characteristic x group) of a split; the four models are not independent (they share the group labels), so the correlation is a descriptive number, not a test.
7. Secondary bootstrap: the same method as the paper (resample the half's polarizer rows of the characteristic with replacement, 2.5th and 97.5th percentile, range rounded to 4 decimals, supported = excludes 0) but 200 resamples instead of 1,000, seed 43.
8. Seeds: splits 42, half-bootstrap 43. The paper's 1,000-resample bootstrap used for the baseline check is seed 42.

## Files
`kappa_halves_per_cell.csv` (every cell: kappas, sign shares, flags), `half_correlation_by_dataset.csv`, `sign_agreement_supported_vs_not.csv`, `supported_again_per_cell.csv`, `supported_again_by_dataset.csv`, `results/settings.csv`, the baseline reproduction is in `../01_baseline_reproduction/`.
