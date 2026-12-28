# Annotator noise: does the alignment survive resampling and removing annotators? (POPQUORN and MHS)

Saved results and the local raw files only, no API call, no environment variable or key read. Script: `annotator_noise.py` (shared code: `../checks_common.py`). CSVs are in `results/`.

## Which datasets have annotator ids, and where the inputs are
| dataset | annotator id | file with per-text ratings | group labels | model labels |
|---|---|---|---|---|
| POPQUORN | yes, `user_id` | `datasets/popquorn/popquorn.csv` | `new_results/min_threshold/polarizers.csv` (`group_label`, minimum 10) | `new_results/popquorn/baseline/<model>.csv` |
| MHS | yes, `annotator_id` | `datasets/mhs/train.parquet` | same | `new_results/mhs/baseline/<model>.csv` |
| Attitudes | **no** (group attributes are lists parallel to the ratings) | `datasets/attitudes/attitudes_embedded.csv` | same | `new_results/attitudes/baseline/<model>.csv` |
| Kumar | **no** (ratings carry attributes, no rater id) | `datasets/kumar/toxicity_ratings.json` | same | `new_results/kumar/baseline/<model>.csv` |

So This analysis covers POPQUORN and MHS only, as expected. The rows given to the models: `new_results/aposteriori_for_models.csv`; paper kappas: `new_results/kappa/default/kappa_by_group.csv` (used only to check the reproduction).

## Setup and checks
- Baseline reproduced first (`../01_baseline_reproduction/baseline_check.csv`): 176/176 cells equal, **23 supported (POPQUORN 6, Kumar 17, Attitudes 0, MHS 0)**.
- The raw ratings are cleaned like `pipeline.clean` (prefilter, map each characteristic, drop ratings with a removed value in any characteristic) but keeping the annotator id. Check (`label_check.csv`): the group labels recomputed from the raw ratings equal the saved `group_label` on all polarizers of both datasets (0 mismatches over 288 polarizer rows); every annotator belongs to exactly one group per characteristic.
- Group-label rule as in the paper: toxic = rating >= 3, majority, exact tie decided by mean >= 3. A group takes part on a text only with at least 2 ratings on it (the package's `min_ratings = 2`).

## Part 1: annotator-level bootstrap
Polarizer set fixed. In each of **1,000 replicates** (seed 42) the annotators of every group of a characteristic are drawn with replacement (as many as the group has; the annotators of a group are those who rated at least one polarizer text of that characteristic), the group's label on every polarizer is recomputed from the drawn annotators' ratings (an annotator drawn twice counts twice), and kappa is recomputed for each model. All four models use the same replicates. The range is the 2.5th and 97.5th percentile; supported = excludes 0 (4 decimals, as in the paper).

Supported alignments (the 6 supported cells of POPQUORN; MHS has none). Paper range = the paper's text bootstrap (1,000 resamples of the polarizers):
| model | characteristic | group | annotators in group | n_texts | kappa | paper range | annotator range | still supported | range, groups with any rating | supported (any rating) | replicates kappa>0 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| chatgpt | age | millenial | 81 | 55 | 0.189 | [0.008, 0.369] | [0.000, 0.303] | False | [0.050, 0.280] | True | 0.967 |
| mistral | education | College degree | 85 | 44 | 0.281 | [0.071, 0.493] | [0.080, 0.429] | True | [0.118, 0.405] | True | 1.0 |
| chatgpt | occupation | Employed | 94 | 52 | 0.296 | [0.048, 0.531] | [0.075, 0.443] | True | [0.108, 0.414] | True | 0.997 |
| deepseek | occupation | Employed | 94 | 52 | 0.414 | [0.144, 0.641] | [0.158, 0.559] | True | [0.181, 0.523] | True | 1.0 |
| gemini | occupation | Employed | 94 | 52 | 0.483 | [0.235, 0.709] | [0.247, 0.624] | True | [0.272, 0.582] | True | 1.0 |
| mistral | occupation | Employed | 94 | 52 | 0.262 | [0.070, 0.463] | [0.137, 0.393] | True | [0.149, 0.354] | True | 1.0 |

**5 of the 6 supported POPQUORN alignments are still supported** under annotator resampling (all four 'Employed' cells and Mistral x College degree). The sixth, ChatGPT x millenial (kappa 0.189), has a lower end of 0.0000 (rounded) and is above 0 in 96.7% of replicates; it is not supported by the strict rule.
MHS has no supported alignment in the paper and none under the annotator bootstrap.

Summary over all cells (width = 97.5th minus 2.5th percentile, mean over cells):
| dataset | supported in paper | cells | supported_annotator_bootstrap | supported_any_rating | mean_width_text_boot | mean_width_annotator_boot |
|---|---|---|---|---|---|---|
| mhs | False | 28 | 0 | 5 | 0.186 | 0.156 |
| popquorn | False | 50 | 9 | 15 | 0.676 | 0.616 |
| popquorn | True | 6 | 5 | 6 | 0.438 | 0.342 |

All 84 cells with both ranges are in `annotator_bootstrap_per_cell.csv` (annotator range next to the paper range, for every model x group).
Annotator ranges are on average narrower than the text-bootstrap ranges, because the polarizers stay fixed; the two ranges measure different things (which texts vs which annotators), they are not alternatives for the same quantity.
9 cells that are NOT supported in the paper have an annotator range above 0 (listed with `supported_annot_boot` = True and `supported_text_boot` = False in the csv; all POPQUORN, e.g. the gen x+ and Gemini cells); this does not change the paper's supported set, which uses the text bootstrap. The reverse (supported in the paper, not under annotator resampling) happens in one cell, above.
Sensitivity (`any rating` columns, `*_any1` in the csv): if a group takes part on a text with 1 rating instead of 2, all 6 supported cells stay supported, and 5 MHS cells and 15 POPQUORN cells that are not supported in the paper become supported, which shows how much the answer depends on very thin groups (many groups have only 1 or 2 ratings per text, see below).

## Part 2: concentration of ratings in few annotators
Share of a group's ratings on the polarizer texts (texts where the group takes part) given by its top 1, 3 and 5 annotators. Summary per dataset (per group: `concentration_by_group.csv`):
| dataset | groups | median_annotators | min_annotators | max_ratings_by_one_annotator | median_top1 | max_top1 | median_top3 | max_top3 | median_top5 | max_top5 |
|---|---|---|---|---|---|---|---|---|---|---|
| mhs | 7 | 55.0 | 26 | 2 | 0.023 | 0.038 | 0.068 | 0.115 | 0.114 | 0.192 |
| popquorn | 14 | 39.500 | 16 | 7 | 0.060 | 0.182 | 0.144 | 0.419 | 0.224 | 0.591 |

In both datasets annotators rate few polarizer texts each (POPQUORN: at most 7 ratings per annotator in a group, MHS: 1 or 2), so no group is dominated by a few annotators except small groups: in POPQUORN the largest top-1 share is 18.2% (Student) and top-5 is up to 59.1%; the three groups behind the six supported alignments:
| dataset | characteristic | group | annotators | ratings_on_polarizers | share_top1 | share_top3 | share_top5 |
|---|---|---|---|---|---|---|---|
| popquorn | age | millenial | 81 | 172 | 0.041 | 0.099 | 0.145 |
| popquorn | education | College degree | 85 | 175 | 0.034 | 0.097 | 0.154 |
| popquorn | occupation | Employed | 94 | 190 | 0.026 | 0.074 | 0.116 |

### Leave-out of the top annotators for the supported alignments
Top annotators = those with the most ratings on the group's polarizer texts (ties broken by id order). Their ratings are removed, the group's label is recomputed on every polarizer from the remaining ratings (a text with fewer than 2 remaining ratings drops out of the group), kappa recomputed, and the paper's text bootstrap (1,000 resamples of the polarizers, seed 42) gives the range.
| model | characteristic | group | top n out | ratings removed | polarizers left | of | kappa full -> left out | range left out | same sign | kappa>0 | still supported | labels_changed |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| chatgpt | age | millenial | 1 | 0.041 | 55 | 55 | 0.189 -> 0.189 | [0.008, 0.369] | True | True | True | 0 |
| chatgpt | age | millenial | 3 | 0.099 | 54 | 55 | 0.189 -> 0.124 | [-0.071, 0.317] | True | True | False | 2 |
| mistral | education | College degree | 1 | 0.034 | 43 | 44 | 0.281 -> 0.220 | [0.022, 0.426] | True | True | True | 2 |
| mistral | education | College degree | 3 | 0.097 | 42 | 44 | 0.281 -> 0.212 | [0.017, 0.421] | True | True | True | 3 |
| chatgpt | occupation | Employed | 1 | 0.026 | 52 | 52 | 0.296 -> 0.296 | [0.048, 0.531] | True | True | True | 0 |
| chatgpt | occupation | Employed | 3 | 0.074 | 51 | 52 | 0.296 -> 0.248 | [0.014, 0.480] | True | True | True | 2 |
| deepseek | occupation | Employed | 1 | 0.026 | 52 | 52 | 0.414 -> 0.414 | [0.144, 0.641] | True | True | True | 0 |
| deepseek | occupation | Employed | 3 | 0.074 | 51 | 52 | 0.414 -> 0.361 | [0.089, 0.601] | True | True | True | 2 |
| gemini | occupation | Employed | 1 | 0.026 | 52 | 52 | 0.483 -> 0.483 | [0.235, 0.709] | True | True | True | 0 |
| gemini | occupation | Employed | 3 | 0.074 | 51 | 52 | 0.483 -> 0.436 | [0.185, 0.664] | True | True | True | 2 |
| mistral | occupation | Employed | 1 | 0.026 | 52 | 52 | 0.262 -> 0.262 | [0.070, 0.463] | True | True | True | 0 |
| mistral | occupation | Employed | 3 | 0.074 | 51 | 52 | 0.262 -> 0.250 | [0.060, 0.448] | True | True | True | 2 |

The sign never changes (all 12 are positive). Support holds in 11 of 12; the exception is ChatGPT x millenial with the top 3 removed (kappa 0.189 -> 0.124, range includes 0, it was the weakest cell: lower end 0.008 before).
Removing the top annotators changes at most 3 group labels, because in these three groups the top 1 holds at most 4.1% and the top 3 at most 9.9% of the ratings.

## Assumptions
1. Annotators of a group = those with at least one rating on a polarizer text of that characteristic after the paper's cleaning; an annotator who never rated a polarizer text cannot change any label, so leaving them out of the draw only changes how many are drawn.
2. A group needs >= 2 ratings on a text (the baseline's `min_ratings`) to be compared there; with drawn annotators the count is weighted (an annotator drawn twice counts twice). The instruction 'skip a text if the group has no rating on it' is the 1-rating version; it is reported as sensitivity (`*_any1` columns). The main version keeps the baseline definition, so a replicate with all annotators once reproduces the paper's labels exactly (checked).
3. Model labels (>= 3), polarizer set, and each polarizer's membership of a group are those of the paper and are not redrawn; only the group labels change.
4. kappa is computed with the package's formula, with the group label varying per replicate; a model label constant over the texts compared gives 0; a replicate with no text gives no kappa and is left out of the percentiles (`replicates_without_kappa`, 0 in all cells shown).
5. Top annotators are ranked by the number of ratings on the polarizer texts of that characteristic; groups of one characteristic are treated separately. Concentration counts ratings on polarizer texts where the group takes part.
6. In part 2 the polarizers that lose their group (fewer than 2 ratings left) are dropped from the kappa and from the text bootstrap (weights x presence).
7. Seeds: annotator bootstrap 42 (one generator per dataset, groups in sorted order, same replicates for the four models); text bootstrap 42 as in the paper.

## Files
`annotator_bootstrap_per_cell.csv`, `concentration_by_group.csv`, `leave_out_top_annotators.csv`, `label_check.csv`, `results/settings.csv`.
