# Changelog

## 1.1.0

**Changed (results differ from 1.0.x)**

- `compute_null` (the exact permutation null of the attribution rates, `polaudit.shuffling_robustness`) now includes the observed assignment of the raters to
  the groups among the assignments, as a standard permutation test does: the chance probability of a text is `attributed / total`. Before, the observed
  assignment was left out: `(attributed - observed) / (total - 1)`. The default is now `exclude_observed=False`; pass `exclude_observed=True` for the 1.0.x numbers.
  The chance rates rise slightly (the effect is largest for texts with few ratings), the excess over chance falls by at most about half a point, and a few
  borderline p-values move across 0.05. The `null` column of the output says `exact, observed included` or `exact, observed excluded`.
  `per_pair_chance_probability.csv` still holds both probabilities (`chance_probability` follows the setting used, `chance_probability_with_observed` is always the new one).

**Changed (wording only)**

- The figures and the figure captions of `model_eda` call the texts the models scored *polarizer texts* instead of *attributed texts*.
- The MHS dimension `ideology` is shown as `politics` in the AU figures of the paper scripts (the data still call it `ideology`).

## 1.0.1

First release under the name `polaudit`.
