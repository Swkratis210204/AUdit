# 5. Is it the prompt or the model?

Stage c of the audit, second half. Reads the files of [doc 3](03_prompts.md): free and repeatable.

## a) Why this step

An alignment result ([doc 4](04_alignment.md)) is only worth reporting if it does not disappear when you change something that should not matter. There are two such things, and they need two checks:

- **The wording of the prompt.** If rewording a question, without adding information, changes many labels, a difference between groups of that size is noise from the wording, not a preference of the model.
- **The model.** If different models disagree with each other, a finding about one model does not transfer to another, and you should not generalize from it.

Run this step whenever you choose or change a prompt or a model, and before you publish an alignment number. It gives the **noise floor** that every alignment difference has to beat.

![Share of civil and toxic labels per model](images/label_shares.png)

## b) Code

```python
from polaudit import compare_prompts, compare_models, model_eda

# same model, same texts, prompt A vs prompt B
compare_prompts("results", datasets=["mydata"], runs=["baseline", "reworded"], models=["chatgpt"], reps=1000)

# model X vs model Y, same prompt, same texts
compare_models("results", datasets=["mydata"], models=["chatgpt", "gemini", "mistral", "deepseek"])["pairwise"]

# how each model uses the scale and how many texts it calls toxic
tables = model_eda("results", datasets=["mydata"], models=["chatgpt", "gemini"])
tables["scores"], tables["labels"]
```

- **`compare_prompts`** pairs the two runs on the texts rated in both. Design tip: change only the wording, keep the scale, the rule and the reply format; keep the texts and seed fixed; use a new `run` name per prompt ([doc 3](03_prompts.md)). The range is a 95% bootstrap with 1,000 resamples.
- **`compare_models`** compares the default-prompt labels of every pair of models. It reports plain agreement and has no resampling, so no range: it is a diagnostic, not a test.
- **`model_eda`** describes each model alone (reads the saved default-prompt ratings). All models must have rated the same texts.

## c) Results

`compare_prompts` (toy data; the second prompt here is a stricter wording):

```
model    first     second  n_texts  label_agreement_pct  label_agreement_ci  kappa  weighted_kappa  spearman  mean_shift
model_a  baseline  strict       40                 50.0        (35.0, 65.0)    0.0            0.67      1.00        1.00
```

| column | meaning |
|---|---|
| `label_agreement_pct` (+ `_ci`) | share of texts with the same toxic/civil label under both prompts, with a 95% range |
| `kappa` | Cohen's kappa of the two sets of labels |
| `weighted_kappa` (+ `_ci`) | the same on the 1-5 scores, where 1 vs 2 counts as closer than 1 vs 5 |
| `spearman` | do the two prompts put the texts in the same order? |
| `mean_shift` | mean of (second score minus first): does the model get harsher or milder? |

The toy "strict" prompt makes the stand-in score civil texts 3 instead of 1: half the labels flip, but the order of the texts is identical (spearman 1.0). That is what a pure shift looks like.

`compare_models(...)["pairwise"]` (toy; the two stand-ins are built as opposites):

```
model_a  model_b  n_texts  spearman  kappa  agreement_pct  pct_toxic_a  pct_toxic_b
model_a  model_b       40     -1.00  -1.00            0.0         50.0         50.0
```

On real data (POPQUORN, 50 texts, four models pooled; R1 and R2 are rewordings that keep the scale, the rule and the reply format):

| pair of prompts | same label | weighted kappa (scores) |
|---|---|---|
| baseline vs R1 | 87.0% | 0.86 |
| baseline vs R2 | 92.5% | 0.89 |
| R1 vs R2 | 93.5% | 0.92 |

and the same texts under the default prompt, pair by pair (154 texts):

| pair of models | Spearman | kappa | same label |
|---|---|---|---|
| ChatGPT, DeepSeek | 0.79 | 0.65 | 83% |
| DeepSeek, Gemini | 0.77 | 0.67 | 84% |
| ChatGPT, Mistral | 0.70 | 0.46 | 73% |
| Gemini, Mistral | 0.66 | 0.43 | 70% |

## d) What it means and what you gain

- **The prompt noise floor.** A rewording that adds no information changed 7% to 13% of labels here; across our four datasets 85% to 98.5% of labels stayed the same. An alignment difference smaller than that is a difference between wordings, not between groups.
  Per model it varies: Mistral is slightly the least stable (90.6% identical labels against 92% to 93% for the others).
- **Models differ more than wordings.** One model against itself under another wording reaches a weighted kappa of 0.63 to 0.88; two different models under the same prompt reach 0.49 to 0.70. Mistral disagrees with the others most. So results for one model do not transfer to another: audit each model you use.
- **Read the label shares, not only agreement.** A dataset where almost every label is one class (MHS) has a high share of equal labels (94% to 100%) but a kappa near 0. There, use the weighted kappa on the scores.
- **A constant label is a red flag.** `model_eda` shows models that give every text the same score or label; they cannot align with any group ([doc 4](04_alignment.md)).
- **Hosted models drift.** Labelling the same texts again with the same settings gave the same label in only 74% to 100% of cases, so a re-run is itself a noise source. Compare runs made with the same settings.

What you gain: a defensible statement of how big an alignment difference has to be before it means something, and whether your finding is about one model or about the behaviour of models. A result that survives a rewording and holds across models is the one to report.
The paper's own version of the prompt check, with its figures, is `paper/ablation_prompt.py`.

**Notebooks:** [07_prompt_sensitivity.ipynb](../notebooks/07_prompt_sensitivity.ipynb), [08_model_eda.ipynb](../notebooks/08_model_eda.ipynb) · **Previous:** [4. Alignment](04_alignment.md)
