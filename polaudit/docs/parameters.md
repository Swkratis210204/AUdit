# Parameters: what you can change

Every rule of the audit is a setting you can change. The defaults are the values we used in the paper. You never need to edit the package code.

You can set a rule in two places:

- in the `DatasetSpec`, so it applies every time, or
- as an argument of one call, so it applies only to that run: `run_dataset(spec, raw=df, min_au_texts=5)`.

## 1. Which texts are attributed

These settings go in the `DatasetSpec`, or in `run_dataset(...)`. They decide which texts and groups the audit keeps.

| setting | default | what it does | when to change it |
|---|---|---|---|
| `scale_max` | 5 | The highest rating on your scale (ratings run from 1 to this). | Always set it to match your data. |
| `toxic_threshold` | 3 | A rating at or above this counts as "toxic", below it as "civil". | If your scale cuts differently (for example 1-7 with 5 or more as "high"). |
| `min_ratings` | 2 | How many ratings a group needs on one text before we trust its opinion. | Raise it to be stricter. One rating is never an opinion. |
| `min_groups` | 2 | How many groups a text needs (each with `min_ratings`) before it can be tested. | Rarely. Raise it if a characteristic has many groups and you only want texts where most of them took part. |
| `min_au_texts` | 10 | A group that appears in fewer attributed texts than this is removed, and the analysis is rerun without it (the "10-text rule"). `0` turns the rule off and keeps every group. | To see whether your result holds with a looser or stricter rule (try 5, 15, 20). |
| `tolerance` | 0 | How much "distance from one peak" (DFU) we still call one peak. 0 means exactly one peak. | If large groups show tiny dips that are only noise (try 0.05). |
| `label_rule` | `"majority_then_mean"` | How a group's position (toxic or civil) is decided: the majority of its ratings, and if it is exactly half and half, its mean rating. `"majority"` and `"mean"` use only one of the two. | If you want one simpler rule. |
| `prefilter` | none | A function that cleans the raw table first (for example, keep texts with at least 4 ratings). | To apply your own cleaning. |
| `dimensions` | | Which characteristics to test, which column holds each, and how raw values become groups. | Always: this describes your data ([1. Data](01_data.md)). |

```python
run_dataset(spec, raw=df)                                 # the defaults
run_dataset(spec, raw=df, min_au_texts=5)                 # groups need 5 attributed texts instead of 10
run_dataset(spec, raw=df, min_au_texts=0)                 # no 10-text rule
run_dataset(spec, raw=df, min_ratings=3, min_groups=3)    # stricter
run_dataset(spec, raw=df, tolerance=0.05, label_rule="mean")
```

`run_dataset(..., cache=path)` saves a large result in a file and reuses it next time. It reuses the file only if the rules are the same.

## 2. The chance check

| function | setting | what it does |
|---|---|---|
| `compute_null`, `attribution_gap` | `demographic=("gender", "race", "age")` | Which characteristics count as demographic when the two kinds are compared. |
| | `min_text_ratings` | How many ratings a text needs to be included. Default: `min_ratings * min_groups`. |
| | `reps`, `seed` | Used by the bootstrap of `attribution_gap`. |
| `compute_null` | `exclude_observed=False` | By default the real assignment of annotators to groups is counted as one of the possible assignments, like in a standard permutation test. `True` leaves it out (this was the default before version 1.1.0). |

`compute_null` draws nothing at random: it counts every possible assignment.

## 3. Asking the models

| function | setting | what it does |
|---|---|---|
| `annotate` | `prompt` | Your prompt function (required). |
| | `run` | The name of this prompt. Results are saved under it. Use a new name for every prompt. |
| | `batch_size=10` | How many texts go in one call to the model. |
| | `parse_retries=2` | How often a reply with the wrong number of scores is asked again before the run stops. |
| | `limit` | Only the first N texts. Use it for a cheap trial run. |
| | `item_words` | The word for a text in the prompt, per dataset (for example "post"). |
| | `scale_max`, `toxic_threshold` | The scale and the cut-off between civil and toxic. |
| `annotate_personas` | `prompt`, `run` | As above. The prompt gets `(text, item, dimension, groups)`. |
| | `seed` | Fixes the order in which the groups are listed to the model. |
| | `max_attempts`, `first_max_tokens` | If a reply is incomplete it is asked again with a bigger answer budget. |
| `sample_inputs` | `n`, `seed` | Keep `n` random texts per dataset. The same `seed` always gives the same texts. |
| `ModelConfig` | `model_id`, `temperature`, `max_tokens` | Which model, how random its answers are (0 = least), and how long an answer may be. |
| | `retries`, `base_url`, `request_extra` | How many times to retry a failed call, a custom endpoint, and options for one provider. |

## 4. Measuring alignment and checking it

| function | setting | what it does |
|---|---|---|
| `compute_kappa` | `reps=1_000` | How many times the texts are redrawn for the 95% range (the bootstrap). |
| | `seed` | Makes the redraws repeatable. |
| | `models` | Which models to include. |
| | `prompt` | `"baseline"` (the default prompt) or `"scd"` (the persona prompt). |
| | `threshold=3` | A model rating at or above this counts as toxic. |
| | `small_n=10` | A characteristic with fewer attributed texts than this is flagged as having few texts. |
| `compute_persona_kappa` | `reps`, `seed`, `models`, `threshold` | The same, for the full table of persona against group. |
| `compute_poles` | `reps` | **Default is 10,000**, not 1,000. Pass `reps=1000` if you want it to match the other calls. |
| | `seed`, `models`, `threshold`, `small_n=5` | As above (`small_n` defaults to 5 here). |
| `compare_prompts` | `runs` | Any number of prompts to compare. |
| | `models`, `reps=1_000`, `seed`, `threshold` | As above. |
| `compare_models`, `model_eda` | `datasets`, `models`, `threshold` | Which datasets and models to compare. `model_eda` also takes the rating `scale`. |

The "95% range" of every interval is the 2.5th to the 97.5th percentile of the bootstrap values: the middle 95% of what we get when the texts are redrawn `reps` times.

## 5. Bring your own

- **A model:** a `ModelConfig` (any OpenAI-compatible endpoint, or Gemini), or your own `Provider` class with a `complete(prompt, max_tokens, temperature)` method.
- **A prompt:** a plain function.
- **A dataset:** a `DatasetSpec` with your own loader.

Nothing else needs to change.
