# Changelog

## Unreleased

**Documentation**

- The nine tutorials are merged into five, each in the same four parts (why the step exists, a short code sample with justifications, results, what they mean): [1. Data](docs/01_data.md) (loading and describing), [2. Polarization and attribution](docs/02_attribution.md), [3. Trying many prompts](docs/03_prompts.md) (default, reworded and persona prompts, and the prompt cookbook), [4. Alignment](docs/04_alignment.md) and [5. Is it the prompt or the model?](docs/05_prompt_vs_model.md).
- [Use cases](docs/00_use_cases.md) merges "why and when" and the use cases. "How to read the results" is removed: every doc now explains how to read its own results.
- The notebooks keep their code; each now names the doc it belongs to, and each doc lists its notebooks.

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

**Documentation**

- New pages: Why and when to use it (docs/00_why_and_when.md, since merged into docs/00_use_cases.md) (the motivation, when to use it on your own data, what the data needs, what the audit does not tell you), How to read the results (since folded into each doc) (what to conclude from each table, with numbers from the saved results) and Use cases
  (own labels without a model, which group a model agrees with, comparing prompts and models, which side a model takes, the minimum group size, other rating scales, a prompt cookbook).
- Both READMEs are rewritten in the order problem, polarization and AU (with figures), then the audit step by step, each step saying why it exists and what its result looks like; tutorials 02, 03, 06, 07, 08 and 09 end with a short "How to read it".
- New figure `concept_au.png` (one text split by gender and by age). `kappa_kumar.png` is redrawn from the current Kumar tables (it showed the early 65-text sample).

## 1.0.1

First release under the name `polaudit`.
