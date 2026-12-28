"""Writes the two summary.md files (02_split_half_replication, 03_annotator_noise) from the csv files of the analyses (no computation of its own).
Run: py new_results/reviewer_checks/write_summaries.py"""
from pathlib import Path
import pandas as pd

R = Path(__file__).resolve().parent
BASE = R / "01_baseline_reproduction"


def md(df, cols=None, fmt=None):
    df = df[cols] if cols else df
    head = "| " + " | ".join(df.columns) + " |\n|" + "---|" * len(df.columns) + "\n"
    rows = []
    for _, r in df.iterrows():
        rows.append("| " + " | ".join((f"{v:.3f}" if isinstance(v, float) and v == v and abs(v) < 1e6 and not float(v).is_integer() else ("" if v != v else str(v))) for v in r) + " |")
    return head + "\n".join(rows) + "\n"


# ------------------------------------------------------------------ A
d = R / "02_split_half_replication"; rs = d / "results"
corr = pd.read_csv(rs / "half_correlation_by_dataset.csv")
types = pd.read_csv(rs / "sign_agreement_supported_vs_not.csv")
cells = pd.read_csv(rs / "kappa_halves_per_cell.csv")
bsd = pd.read_csv(rs / "supported_again_by_dataset.csv")
bsc = pd.read_csv(rs / "supported_again_per_cell.csv")
cover = pd.read_csv(BASE / "polarizer_coverage.csv")
base = pd.read_csv(BASE / "baseline_check.csv")
t = types.rename(columns={"cell_type": "cells of", "mean_share_same_sign": "same sign in both halves", "mean_share_above_zero_both": "kappa > 0 in both halves", "mean_share_below_zero_both": "kappa < 0 in both",
                          "min_share_same_sign": "worst cell, same sign", "cells_flagged_half_lt5": "cells with a half < 5 polarizers"})
flag = cells[cells["flag_half_lt5"]].groupby(["dataset"]).size().rename("cells_flagged").reset_index()
nsf = cells[~cells["supported_full"]].groupby(["dataset", "flag_half_lt5"])[["share_same_sign", "share_above_zero_both"]].mean().round(3).reset_index()
a = f"""# Split-half replication of the default-prompt alignments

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
""" + "\n".join(f"| {r.dataset} | {r.usable_rows} | {r.usable_distinct_texts} | {r.usable_distinct_texts // 2} | {int(corr.set_index('dataset').loc[r.dataset, 'cells'])} | {int(cells[(cells.dataset == r.dataset) & cells.supported_full].shape[0])} |" for r in cover.itertuples()) + f"""

## 1. Correlation of kappa between half A and half B (all cells), averaged over the 1,000 splits
Per split the Pearson correlation of the cells' kappas in A and in B is computed (cells where a half has no kappa are skipped), then averaged over splits.
{md(corr, ["dataset", "cells", "splits_with_a_correlation", "mean_pearson", "pearson_p2.5", "pearson_p97.5", "mean_spearman"])}
The correlation is low to moderate. Many cells are near zero in the full data, and such cells have no stable ordering between halves; the supported cells are the stable ones (next table).

## 2 and 3. Sign agreement: supported cells vs the others
Per cell the share of the 1,000 splits in which kappa has the same sign in both halves, and in which it is above zero in both (a kappa of exactly 0 counts as no sign); the table averages over the cells.
Attitudes and MHS have no supported cells, so only the comparison rows exist there. The 'not supported' rows are the paper's cells whose 95% range includes 0.
{md(t, ["dataset", "cells of", "cells", "same sign in both halves", "kappa > 0 in both halves", "kappa < 0 in both", "worst cell, same sign", "cells with a half < 5 polarizers"])}
Reading: the 23 supported alignments keep their sign in both halves in 97.4% of the splits on average (worst single cell 93.7%) and are above zero in both halves in 97.4% (for these cells the two shares coincide: kappa is never negative in both halves).
Non-supported cells agree in sign in 42.5% of the splits on average (chance level for independent signs is 50%, and many of these cells have kappa 0 in a half, which counts as disagreement),
above zero in both halves in 24.4%.

Caveat for the comparison rows: in Attitudes (all 40 cells), POPQUORN (32 of 50) and MHS (8 of 28) a half has fewer than 5 polarizers for the group in at least one split (flag `flag_half_lt5` in `kappa_halves_per_cell.csv`), so those rows are noisy by construction.
The same non-supported cells split by the flag (`flag_half_lt5` True = a half had fewer than 5 polarizers in at least one split; False = never). The unflagged rows are the fairer comparison with the supported cells:

{md(nsf)}
No supported cell is flagged: in none of the 1,000 splits does a half have fewer than 5 polarizers for them (the smallest count seen is in `min_n_half`).

## Secondary: is a supported alignment supported again inside a half? (200 bootstrap resamples per half)
**A half has half the texts, so a wider range and lower support are expected. The main outcome is the sign and the point estimate (tables above), not this.**
Per supported cell: share of the 2 x 1,000 halves whose 95% range (200 resamples of the half's polarizers) excludes 0, and share of splits in which both halves are supported.
{md(bsd.rename(columns={"share_halves_supported_again": "halves supported again", "share_halves_supported_same_sign_as_full": "... with the full-data sign", "share_splits_supported_in_both_halves": "both halves supported"}))}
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
"""
(d / "summary.md").write_text(a, encoding="utf8")

# ------------------------------------------------------------------ B
d = R / "03_annotator_noise"; rs = d / "results"
b1 = pd.read_csv(rs / "annotator_bootstrap_per_cell.csv")
conc = pd.read_csv(rs / "concentration_by_group.csv")
b2 = pd.read_csv(rs / "leave_out_top_annotators.csv")
chk = pd.read_csv(rs / "label_check.csv")
sup = b1[b1["supported_text_boot"]].copy()
sup["paper range"] = sup.apply(lambda r: f"[{r.text_boot_low:.3f}, {r.text_boot_high:.3f}]", axis=1)
sup["annotator range"] = sup.apply(lambda r: f"[{r.annot_boot_low:.3f}, {r.annot_boot_high:.3f}]", axis=1)
sup["range, groups with any rating"] = sup.apply(lambda r: f"[{r.annot_boot_low_any1:.3f}, {r.annot_boot_high_any1:.3f}]", axis=1)
sup["replicates kappa>0"] = sup["share_replicates_kappa_gt0"]
sup = sup.rename(columns={"annotators": "annotators in group", "kappa_full": "kappa", "supported_annot_boot": "still supported", "supported_annot_boot_any1": "supported (any rating)"})
tab = b1.groupby(["dataset", "supported_text_boot"]).agg(cells=("kappa_full", "size"), supported_annotator_bootstrap=("supported_annot_boot", "sum"), supported_any_rating=("supported_annot_boot_any1", "sum"),
                                                        mean_width_text_boot=("width_text_boot", "mean"), mean_width_annotator_boot=("width_annot_boot", "mean")).round(3).reset_index().rename(columns={"supported_text_boot": "supported in paper"})
newly = b1[(~b1["supported_text_boot"]) & b1["supported_annot_boot"]]
lo = b2.copy()
lo["kappa full -> left out"] = lo.apply(lambda r: f"{r.kappa_full:.3f} -> {r.kappa_left_out:.3f}", axis=1)
lo["range left out"] = lo.apply(lambda r: f"[{r.ci_low_left_out:.3f}, {r.ci_high_left_out:.3f}]", axis=1)
lo = lo.rename(columns={"left_out_top": "top n out", "ratings_removed_share": "ratings removed", "texts_left": "polarizers left", "texts_full": "of", "same_sign": "same sign", "above_zero": "kappa>0", "supported_left_out": "still supported"})
c = conc.copy()
cs = c.groupby("dataset").agg(groups=("group", "size"), median_annotators=("annotators", "median"), min_annotators=("annotators", "min"), max_ratings_by_one_annotator=("max_ratings_one_annotator", "max"),
                              median_top1=("share_top1", "median"), max_top1=("share_top1", "max"), median_top3=("share_top3", "median"), max_top3=("share_top3", "max"), median_top5=("share_top5", "median"), max_top5=("share_top5", "max")).round(3).reset_index()
n_sup = int(sup["still supported"].sum())
bsum = f"""# Annotator noise: does the alignment survive resampling and removing annotators? (POPQUORN and MHS)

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
- The raw ratings are cleaned like `pipeline.clean` (prefilter, map each characteristic, drop ratings with a removed value in any characteristic) but keeping the annotator id. Check (`label_check.csv`): the group labels recomputed from the raw ratings equal the saved `group_label` on all polarizers of both datasets (0 mismatches over {int(chk.polarizer_rows.sum())} polarizer rows); every annotator belongs to exactly one group per characteristic.
- Group-label rule as in the paper: toxic = rating >= 3, majority, exact tie decided by mean >= 3. A group takes part on a text only with at least 2 ratings on it (the package's `min_ratings = 2`).

## Part 1: annotator-level bootstrap
Polarizer set fixed. In each of **1,000 replicates** (seed 42) the annotators of every group of a characteristic are drawn with replacement (as many as the group has; the annotators of a group are those who rated at least one polarizer text of that characteristic), the group's label on every polarizer is recomputed from the drawn annotators' ratings (an annotator drawn twice counts twice), and kappa is recomputed for each model. All four models use the same replicates. The range is the 2.5th and 97.5th percentile; supported = excludes 0 (4 decimals, as in the paper).

Supported alignments (the 6 supported cells of POPQUORN; MHS has none). Paper range = the paper's text bootstrap (1,000 resamples of the polarizers):
{md(sup, ["model", "characteristic", "group", "annotators in group", "n_texts", "kappa", "paper range", "annotator range", "still supported", "range, groups with any rating", "supported (any rating)", "replicates kappa>0"])}
**{n_sup} of the 6 supported POPQUORN alignments are still supported** under annotator resampling (all four 'Employed' cells and Mistral x College degree). The sixth, ChatGPT x millenial (kappa 0.189), has a lower end of 0.0000 (rounded) and is above 0 in 96.7% of replicates; it is not supported by the strict rule.
MHS has no supported alignment in the paper and none under the annotator bootstrap.

Summary over all cells (width = 97.5th minus 2.5th percentile, mean over cells):
{md(tab)}
All {len(b1)} cells with both ranges are in `annotator_bootstrap_per_cell.csv` (annotator range next to the paper range, for every model x group).
Annotator ranges are on average narrower than the text-bootstrap ranges, because the polarizers stay fixed; the two ranges measure different things (which texts vs which annotators), they are not alternatives for the same quantity.
{len(newly)} cells that are NOT supported in the paper have an annotator range above 0 (listed with `supported_annot_boot` = True and `supported_text_boot` = False in the csv; all POPQUORN, e.g. the gen x+ and Gemini cells); this does not change the paper's supported set, which uses the text bootstrap. The reverse (supported in the paper, not under annotator resampling) happens in one cell, above.
Sensitivity (`any rating` columns, `*_any1` in the csv): if a group takes part on a text with 1 rating instead of 2, all 6 supported cells stay supported, and 5 MHS cells and 15 POPQUORN cells that are not supported in the paper become supported, which shows how much the answer depends on very thin groups (many groups have only 1 or 2 ratings per text, see below).

## Part 2: concentration of ratings in few annotators
Share of a group's ratings on the polarizer texts (texts where the group takes part) given by its top 1, 3 and 5 annotators. Summary per dataset (per group: `concentration_by_group.csv`):
{md(cs)}
In both datasets annotators rate few polarizer texts each (POPQUORN: at most 7 ratings per annotator in a group, MHS: 1 or 2), so no group is dominated by a few annotators except small groups: in POPQUORN the largest top-1 share is {c[c.dataset == 'popquorn'].share_top1.max():.1%} (Student) and top-5 is up to {c[c.dataset == 'popquorn'].share_top5.max():.1%}; the three groups behind the six supported alignments:
{md(c[c.apply(lambda r: ((sup.dataset == r.dataset) & (sup.characteristic == r.characteristic) & (sup.group == r.group)).any(), axis=1)], ["dataset", "characteristic", "group", "annotators", "ratings_on_polarizers", "share_top1", "share_top3", "share_top5"])}
### Leave-out of the top annotators for the supported alignments
Top annotators = those with the most ratings on the group's polarizer texts (ties broken by id order). Their ratings are removed, the group's label is recomputed on every polarizer from the remaining ratings (a text with fewer than 2 remaining ratings drops out of the group), kappa recomputed, and the paper's text bootstrap (1,000 resamples of the polarizers, seed 42) gives the range.
{md(lo, ["model", "characteristic", "group", "top n out", "ratings removed", "polarizers left", "of", "kappa full -> left out", "range left out", "same sign", "kappa>0", "still supported", "labels_changed"])}
The sign never changes (all 12 are positive). Support holds in {int(b2.supported_left_out.sum())} of {len(b2)}; the exception is ChatGPT x millenial with the top 3 removed (kappa 0.189 -> 0.124, range includes 0, it was the weakest cell: lower end 0.008 before).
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
"""
(d / "summary.md").write_text(bsum, encoding="utf8")
print("ok")
