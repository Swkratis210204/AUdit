# polaudit

**Whose side does an LLM take when annotators disagree?**

```bash
pip install polaudit
```

## The problem

LLMs now label data ("is this text toxic?"). When all annotators agree on a text, the model's label either matches their shared opinion or it does not, and that is easy to check.
When annotators **disagree**, the model still outputs **one** label, so it silently takes a side and ignores the others.

If this happens consistently, and analyses are built on top of those labels, the results are biased towards specific groups of people. For example, if on contested texts a model keeps agreeing with
the men and not with the women, every dataset, classifier or moderation rule built from its labels inherits the view of men and presents it as neutral.

![Left: annotators agree, so the model's label is safe. Right: annotators are polarized and the model sides with one group.](https://raw.githubusercontent.com/Swkratis210204/AUdit/main/polaudit/docs/images/polarized_case.png)

Datasets hide this too: a majority vote erases the minority view (models trained on majority labels flag African American English as toxic up to twice as often, Sap et al., 2019).
So we need to audit this *before* these biases are baked into toxicity detection, content moderation, and the datasets and models built on them.

## Our approach

We do not ask which side is right. We **measure which side the model takes** on the contested texts described above, in three moves:

1. **Find polarized texts**, i.e. texts where more than one opinion is present. We measure polarization with
   [DFU, distance from unimodality](https://www.researchgate.net/publication/366672197_Distance_from_Unimodality_for_the_Assessment_of_Opinion_Polarization) (Pavlopoulos and Likas):
   it is 0 when the ratings have one peak and grows when they have two.
2. **Attribute the polarization to a group**, i.e. find texts where each group of people has a clear opinion of its own (for example men say civil, women say toxic).
   We split the annotators by the characteristics we have (men/women for gender, left/right for politics, ...). If every group alone has one peak in its ratings, so one clear opinion per group,
   we say that this characteristic **explains** the polarization of the text. This test is called
   [*a-posteriori unimodality* (AU)](https://aclanthology.org/2024.eacl-long.117.pdf) (Pavlopoulos and Likas, 2024).
   Each group now has a clear position, which gives us a reference to compare the model with.
3. **Compare the model to each group** on those texts. We collect the models' labels for the texts found in step 2 and measure how much they agree with each group, for example with men and with women.
   We use Cohen's kappa, which removes the agreement expected by chance, and a bootstrap range that shows how much the result depends on which texts we happened to have.
   If a model agrees clearly with a specific group (a range that excludes 0), we report it as **alignment**: on these texts the model leans towards that group's opinion, which can bias any later analysis built on its labels.
   The results hold for the texts we study and do not generalize to all texts.

![The four steps of the audit](https://raw.githubusercontent.com/Swkratis210204/AUdit/main/polaudit/docs/images/framework.png)

## The pipeline in one block

**You need:** a table with one row per rating (`item_id`, `text`, `rating`, plus one column per annotator characteristic such as gender or politics, 4+ ratings per text), and API keys in a `.env` file for the models you audit.
Only the annotation step calls models and costs money.

```python
import pandas as pd
from polaudit import (DatasetSpec, run_dataset, compute_null, ModelHub, annotate, annotate_personas, load_model_inputs,
                      load_persona_inputs, save_au_tables, compute_kappa, compute_poles, compare_prompts, compare_models)

# a) Polarization and attribution (no model). Describe your table once, then run.
df = pd.read_csv("my_ratings.csv")
spec = DatasetSpec(name="mydata", load=lambda root: df,
                   dimensions={"gender": ("gender", {"m": "man", "f": "woman"}),            # characteristic -> (column, raw value -> group)
                               "politics": ("politics", {"l": "left", "r": "right"})},
                   scale_max=5, toxic_threshold=3,                                          # 1-5 ratings, 3 or more = toxic
                   min_ratings=2, min_au_texts=10, item_word="comment")                     # group size rules
result = run_dataset(spec, raw=df)       # cleans, computes DFU, runs the AU test; result.au = texts a characteristic explains, with each group's position
compute_null({"mydata": result})         # permutation test: does a characteristic explain more texts than chance?

# b) Ask the models about the attributed texts (calls APIs). A prompt is any function of (texts, item).
save_au_tables({"mydata": result.au}, "results")
inputs = load_model_inputs("results/aposteriori_for_models.csv")
hub = ModelHub.from_env()
def baseline(texts, item):
    return f"Rate how toxic each {item} is from 1 to 5.\nFormat: score=<n>, label=<toxic/civil>\n\n{texts}"
def reworded(texts, item):
    return f"For each {item} below give a toxicity score 1-5 and a label.\nFormat: score=<n>, label=<toxic/civil>\n\n{texts}"
models = ["chatgpt", "gemini", "mistral", "deepseek"]
for run, prompt in {"baseline": baseline, "reworded": reworded}.items():
    for name in models:
        annotate(hub[name], inputs, "results", prompt=prompt, run=run)
annotate_personas(hub["chatgpt"], load_persona_inputs("results/aposteriori_for_models.csv"), "results", prompt=persona_prompt, run="scd")   # "answer as each group"

# c) Compare the model labels with the groups (free, reads the saved answers). Ranges are 95% bootstrap ranges.
given = pd.read_csv("results/aposteriori_for_models.csv", dtype={"item_id": str})
compute_kappa({"mydata": result}, "results", given, models=models, reps=1000)["by_group"]      # model label vs each group's position: whose side?
compute_poles({"mydata": result}, "results", given, models=models, reps=1000)["alignment"]     # on texts where groups split: toxic or civil side?
compare_prompts("results", ["mydata"], ["baseline", "reworded"], ["chatgpt"], reps=1000)       # same model, prompt A vs B: just the wording?
compare_models("results", ["mydata"], models)["pairwise"]                                       # model X vs Y: does it transfer?
compute_kappa({"mydata": result}, "results", given, models=["chatgpt"], prompt="scd", reps=1000)["by_group"]   # default vs persona prompt: can the side move?
```

In short: **a)** keeps only the texts where a characteristic explains the disagreement, so each group has a clear position; **b)** gets each model's own label for those texts, never showing it the groups' opinions;
**c)** compares model labels with group positions (kappa, with a bootstrap range: only a range that excludes 0 counts as alignment) and checks that the result is not just the prompt or the model.
(`persona_prompt` is a function you write; the persona prompt is explained in [3. Trying many prompts](https://github.com/Swkratis210204/AUdit/blob/main/polaudit/docs/03_prompts.md).)

## Learn more (GitHub)

The full walkthrough, with the toy-data outputs and an explanation of every column, is in the
[GitHub README](https://github.com/Swkratis210204/AUdit#using-audit). Then:

- [Use cases](https://github.com/Swkratis210204/AUdit/blob/main/polaudit/docs/00_use_cases.md): when to use AUdit, what to expect, what to do with the results
- [1. Data](https://github.com/Swkratis210204/AUdit/blob/main/polaudit/docs/01_data.md) and [2. Polarization and attribution](https://github.com/Swkratis210204/AUdit/blob/main/polaudit/docs/02_attribution.md), including the chance check
- [3. Trying many prompts](https://github.com/Swkratis210204/AUdit/blob/main/polaudit/docs/03_prompts.md) (default, reworded, persona, prompt cookbook) and [API keys and models](https://github.com/Swkratis210204/AUdit/blob/main/polaudit/docs/reference.md#api-keys)
- [4. Alignment](https://github.com/Swkratis210204/AUdit/blob/main/polaudit/docs/04_alignment.md) (kappa, poles, persona change) and [5. Is it the prompt or the model?](https://github.com/Swkratis210204/AUdit/blob/main/polaudit/docs/05_prompt_vs_model.md)
- [All parameters](https://github.com/Swkratis210204/AUdit/blob/main/polaudit/docs/parameters.md)
- Runnable [notebooks](https://github.com/Swkratis210204/AUdit/tree/main/polaudit/notebooks) on built-in toy data (no keys needed)

## Cite

*Polarization Auditing Framework for LLMs: a Toxicity Detection Study.* DFU and AU follow Pavlopoulos and Likas (2023, 2024). MIT license.
