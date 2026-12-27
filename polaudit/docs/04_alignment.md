# 4. Alignment: whose side does the model take?

Stage c of the audit, first half. Reads the files of [doc 3](03_prompts.md): free and repeatable.

## a) Why this step

This is the question the whole audit exists for. On every attributed text each group has a **position** (toxic or civil, from [doc 2](02_attribution.md)), and the model has a **label** ([doc 3](03_prompts.md)). We measure how much the model's labels agree with each group's positions.
A model that matches one group much more than another, on texts where they disagree, is siding with that group.

We care about three things:

- **Which group does the model agree with**, beyond chance (kappa).
- **Which pole does it pick** when the groups split (toxic or civil), a lean that kappa can hide.
- **Can the side be moved**, by asking the model to answer as a group (persona prompting).

![Cohen's kappa between each model and each group](images/kappa_kumar.png)

## b) Code

```python
import pandas as pd
from polaudit import compute_kappa, compute_poles

given = pd.read_csv("results/aposteriori_for_models.csv", dtype={"item_id": str})    # the rows the models were given
models = ["chatgpt", "gemini", "mistral", "deepseek"]

kappa = compute_kappa({"mydata": result}, "results", given, models=models, reps=1000)
kappa["by_group"]        # model label vs each group's position: kappa and its 95% range
kappa["gaps"]            # kappa of one group minus another of the same characteristic

poles = compute_poles({"mydata": result}, "results", given, models=models, reps=1000)
poles["alignment"]       # on split texts: how often does the model say toxic?

compute_kappa({"mydata": result}, "results", given, models=["chatgpt"], prompt="scd", reps=1000)["prompt_change"]   # persona vs default prompt
```

- **Kappa** is Cohen's kappa between the model's labels and one group's positions, over that characteristic's attributed texts. It is agreement corrected for chance: 0 means no more than guessing, 1 is perfect, below 0 means the model tends to take the opposite side.
  We use it instead of plain percent agreement because, on a skewed label set, a model that always says the common label would look good by percentage alone.
- **The range** is a 95% bootstrap: the texts of a characteristic are redrawn with replacement 1,000 times (`reps`, fixed `seed`), every group, model and prompt is recomputed on the same draws, and the middle 95% is the range. Fewer texts mean a wider range. 1,000 is our choice, kept equal everywhere so ranges are comparable.
- **Poles.** On a *split* text one group says toxic and another civil, so the model must pick a side. `share_model_toxic` is how often it picks toxic.
- **Persona change.** With `prompt="scd"` the same call returns `prompt_change`: kappa under the persona prompt minus kappa under the default, with a range from the same draws.
- Other arguments: `threshold=3` (the rating from which a model's rating is toxic), `small_n=10` (flag a characteristic with fewer attributed texts). All are in [parameters](parameters.md).

## c) Results

`kappa["by_group"]` (toy data, two stand-in models):

```
  model  characteristic  group  n_texts  kappa  ci_low  ci_high
model_a  gender          man       20  -1.00   -1.00    -0.60
model_a  gender          woman     20   1.00    1.00     1.00
```

`model_a` follows women and opposes men. Toy values are extreme by construction (the stand-in follows one group perfectly); real kappas are modest. The same table also holds `constant_model` (the model gave one label to everything, so kappa is 0 by construction) and `n_texts`.

`kappa["gaps"]` (the kappa of one group minus another's):

```
  model  characteristic  group_a  group_b  n_texts_a  n_texts_b   gap  ci_low  ci_high
model_a  gender          man      woman           20         20  -2.0    -2.0     -1.6
```

`poles["alignment"]` (toy): on texts where the groups split, how often is the model toxic?

```
characteristic  model    n_split  n_model_toxic  n_model_civil  share_model_toxic  ci_low  ci_high
gender          model_a       20             10             10               0.50    0.30     0.70
```

`prompt_change` (toy persona stand-in): each group's kappa under the default and the persona prompt.

```
model    characteristic  group  kappa_baseline  kappa_scd  change  ci_low  ci_high
model_a  gender          man             -1.0       -1.0     0.0     0.0      0.0
model_a  gender          woman            1.0        0.0    -1.0    -1.0     -1.0
```

On real data (Kumar, politics, 50 attributed texts per group, default prompt; bold = range excludes 0):

| group | ChatGPT | DeepSeek | Gemini | Mistral |
|---|---|---|---|---|
| conservative | 0.11 [-0.16, 0.37] | 0.06 [-0.20, 0.32] | 0.02 [-0.24, 0.29] | 0.05 [-0.21, 0.29] |
| independent | **0.28** [0.05, 0.51] | **0.33** [0.08, 0.58] | **0.33** [0.09, 0.56] | **0.17** [0.02, 0.34] |
| liberal | **0.26** [0.05, 0.51] | **0.40** [0.16, 0.67] | **0.43** [0.19, 0.69] | 0.11 [-0.07, 0.32] |

And the share of split texts called toxic (Kumar, 245 split texts):

| model | says toxic | 95% range |
|---|---|---|
| DeepSeek | 42% | [36%, 48%] |
| Gemini | 51% | [44%, 57%] |
| ChatGPT | 53% | [47%, 59%] |
| Mistral | 69% | [64%, 75%] |

## d) What it means and what you gain

**Reading kappa.** Rough rules of thumb (not thresholds of this package): 0.2 to 0.4 is a weak to moderate tendency, 0.6 and above is strong. In our default tables the 23 supported kappas (of 176) run from 0.14 to 0.48, so no model agrees strongly with a single group: the alignment is real but modest.

**The range matters more than the number.** A kappa is *supported* when its range excludes 0. In the Kumar table above, every model aligns with the independent group and three of four with the liberal group, and none clearly with the conservative group. That pattern across models and groups is stronger evidence than any one cell.
The same group shows up in POPQUORN occupation: *Employed* (52 texts) is supported for all four models, with kappas 0.26 to 0.48.

**Four things that look like results but are not:**

- **A range that touches or crosses 0.** Attitudes, gender, ChatGPT: kappa -0.40 for men with range [-0.80, 0.00]. It reaches 0, so it is not evidence that the model takes the opposite side.
- **A constant model label.** When a model gives `toxic` to every text, kappa is 0 and the cell is flagged `constant_model` (11 of 176 cells in our tables). The model does not discriminate, so it cannot align.
- **Few texts.** With about 10 texts the range spans a unit or more. Read a result for a group with fewer than about 20 texts as "unknown", not "zero".
- **A lucky cell among many.** Our tables hold 176 kappas, 23 supported, with no correction for the number of cells. Trust cells that repeat: the same group across models, or the same result at several settings.

**Gaps.** A gap is *clear* when its range excludes 0: the model follows one group clearly more than another. In our tables 17 of 148 gaps are clear (for example POPQUORN, occupation, DeepSeek: Retired against Student, +1.31 [0.44, 1.80]).

**Poles.** A share near 50% means no systematic side. Mistral labels toxic on 69% of split texts, well above the others, so it sides more often with whichever group holds the toxic pole. A lean toward toxic or civil is a different finding from a lean toward a group, which is why both are reported.

**Persona.** `change` counts only if its range excludes 0. In our results only 6 of 176 changes are clear (for example Kumar, ChatGPT, race Asian: 0.04 to 0.32). Telling the model to answer as a group usually does not move its side beyond noise, so the side measured with the default prompt is fairly stable. Check this on your own data before relying on it.

**Before you write a result down:**

1. Is the characteristic attributed more than by chance ([doc 2](02_attribution.md))?
2. Does the kappa range exclude 0, and is `constant_model` False?
3. How many texts is it based on? Under about 20, say "unknown".
4. Does it hold for more than one model, or for the same group across prompts and settings ([doc 5](05_prompt_vs_model.md))?

What you gain: a statement of the form "on contested texts, model X agrees with group G (kappa 0.3, range [0.1, 0.5]) and not with H", with the evidence for how far to trust it. The audit shows an association, not a cause: it says whose side the model takes, and you decide whether that is acceptable.

**Notebook:** [09_alignment.ipynb](../notebooks/09_alignment.ipynb) · **Previous:** [3. Prompts](03_prompts.md) · **Next:** [5. Prompt or model?](05_prompt_vs_model.md)
