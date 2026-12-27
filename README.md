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

![Left: annotators agree, so the model's label is safe. Right: annotators are polarized and the model sides with one group.](polaudit/docs/images/polarized_case.png)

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
   The results hold for the texts we study and do not generalize to all texts. The goal is to avoid propagating such bias into analyses based on datasets that carry it.

The audit is these three moves plus a check that the result is stable when the prompt or the model changes (the fourth box below). In the code they become three stages:
**a)** moves 1 and 2, **b)** collecting the model labels, **c)** move 3 and the stability checks.

![The four steps of the audit](polaudit/docs/images/framework.png)

## What you need

| | What |
|---|---|
| **Annotated dataset** | A long table, one row per rating: `item_id`, `text`, `rating` (ordinal, e.g. 1-5) and one **metadata column per annotator characteristic** (gender, politics, age, ...). Several annotators per text (4+), and enough contested texts (about 10 per group). Used in stage a. |
| **Model access** | An API key for each model you audit, in a `.env` file (ChatGPT, Gemini, Mistral and DeepSeek work out of the box; any OpenAI-compatible endpoint, including a local one, can be added). Only stage b calls models and costs money. |
| **Install** | `pip install polaudit` |

No dataset yet? The built-in toy data (`polaudit.toy`) and the four public datasets (Kumar, POPQUORN, MHS, Attitudes; [where to get them](polaudit/docs/reference.md#data)) let you try everything.
Keys, model choice and the `.env` format: [reference](polaudit/docs/reference.md#api-keys).

## Using AUdit

Three stages. Each one runs on its own, and each has a tutorial (see [Docs](#docs)).

### a) Load your data, measure polarization and attribution

**Goal:** find the texts where annotators disagree *and* the disagreement splits cleanly along a characteristic (gender, politics, ...). Only on those texts can we say which group a model sides with, so this stage decides what we send to the models. No model is called.

**Input:** one table, one row per rating (toy data shown). The same text appears once per annotator, and each row carries that annotator's characteristics, otherwise we could see disagreement but not whom it separates.

| item_id | text | rating | gender | politics | age |
|---|---|---|---|---|---|
| t1 | Toy comment number 1. | 4 | m | left | young |
| t1 | Toy comment number 1. | 2 | m | right | old |
| t1 | Toy comment number 1. | 1 | f | right | young |

Describe the table once with a `DatasetSpec`, then call `run_dataset`:

```python
import pandas as pd
from polaudit import DatasetSpec, run_dataset

df = pd.read_csv("my_ratings.csv")        # item_id, text, rating, gender, politics, age, ...

spec = DatasetSpec(
    name="mydata",
    load=lambda root: df,
    dimensions={                                            # characteristic -> (column, raw value -> group)
        "gender":   ("gender",   {"m": "man", "f": "woman"}),
        "politics": ("politics", {"l": "left", "r": "right", "c": "center"}),
    },
    scale_max=5,                  # ratings run from 1 to 5
    toxic_threshold=3,            # a rating of 3 or more counts as "toxic"
    min_ratings=2,                # a group needs 2+ ratings on a text to be compared
    min_au_texts=10,              # a group needs 10+ attributed texts to be kept
    item_word="comment",          # how a text is called in prompts
)
result = run_dataset(spec, raw=df)       # raw=df: use this table directly
```

- `dimensions`: the characteristics to test and how raw codes become readable groups. A raw value you do not list (e.g. "prefer not to say") is dropped, so only groups you chose are compared.
- `scale_max`: DFU is computed on the histogram of ratings, so it needs the scale.
- `toxic_threshold`: models and annotators must be compared on the same binary label: at or above this is "toxic", below is "civil".
- `min_ratings`: one rating is not a group's opinion, so a group needs at least this many on a text to count.
- `min_au_texts` (the 10-text rule): a group in only a few attributed texts is too little evidence to compare a model against, so it is removed and the analysis recomputed.
- `item_word`: only used to write prompts ("rate each comment").

`run_dataset` never calls a model. It (1) cleans the table (optional `prefilter`, raw values to groups, unmapped ratings dropped), (2) computes DFU of every text, (3) runs the AU test for every characteristic, (4) applies the 10-text rule, and (5) returns a `DatasetResult`.
Public datasets come as ready-made specs (`get_spec("kumar")`, `"popquorn"`, `"mhs"`, `"attitudes"`), and any rule can be overridden per run, e.g. `run_dataset(spec, min_au_texts=5)`.

**`result.describe()`** reports the cleaning:

```
ratings 1,440 -> 1,440 | items 60 -> 60
ratings with a removed value, per dimension: {'gender': 0, 'politics': 0, 'age': 0}
ratings left per item: {24: 60}
```

- Line 1: ratings and texts before -> after cleaning (nothing lost here; on real data a drop shows what cleaning cost).
- Line 2: ratings dropped per characteristic because their value was not in your mapping. A large number means your mapping excludes many annotators.
- Line 3: `{ratings per text: number of texts}`, so `{24: 60}` = all 60 texts have 24 ratings. On real data you might see `{4: 120, 5: 300}`. Texts with few ratings are weak evidence.

**`result.au`** has one row per text that a characteristic explains. These are exactly the texts sent to the models in stage b.

```
dimension item_id                   text  n_ratings   dfu  kept_groups                        group_label
   gender      t2  Toy comment number 2.         24  0.50  [man, woman]  {'man': 'toxic', 'woman': 'civil'}
   gender      t5  Toy comment number 5!         24  0.50  [man, woman]  {'man': 'civil', 'woman': 'toxic'}
   gender      t8  Toy comment number 8.         24  0.88  [man, woman]  {'man': 'toxic', 'woman': 'civil'}
```

- `dimension`: the characteristic that explains the text. `dfu`: how polarized it is (0 = one peak). `n_ratings`: how much evidence the row rests on. `kept_groups`: groups with enough ratings.
- `group_label`: **each group's position** (toxic or civil: the group's majority against `toxic_threshold`). This is the reference the model is compared to.
- First row: *text t2 is polarized (DFU 0.50); split by gender, each group agrees within itself, men think it is toxic and women civil.* If a model calls t2 toxic, it sides with the men.

**Is it more than chance?** A characteristic can "explain" some texts by luck. `compute_null` is a permutation test: it re-deals each text's ratings to its annotators in every possible way (group sizes fixed), reruns the AU test, and counts how many texts get attributed by chance. It is exact, nothing is drawn at random.

```python
from polaudit import compute_null
compute_null({"mydata": result})["per_characteristic"]
```

```
characteristic  testable  observed_attributed  observed_pct  chance_mean_pct  excess_pct   p
gender                40                   20          50.0              0.0        50.0   ~0
age                   40                    0           0.0              0.0         0.0   1.0
```

- `observed_pct` is the share of testable texts the characteristic explains, `chance_mean_pct` the share under random assignment of annotators. Only a clear `excess_pct` (and small `p`) makes a characteristic worth studying. Toy values are planted, so chance is 0.

### b) Prompt models and collect their annotations

**Goal:** get each model's own toxic/civil label for every attributed text. The model sees only the text, never the groups' opinions, so its label is an independent answer to compare with them later.
Each way of prompting is a separate use case: a plain prompt (whose side does the model take?), reworded prompts (is the result stable?), persona prompting (can the side be moved?). Run the ones your question needs.
**This stage calls the models' APIs and can cost money**; everything else in AUdit is free.

```python
from polaudit import ModelHub, annotate, load_model_inputs, save_au_tables

save_au_tables({"mydata": result.au}, "results")          # writes results/aposteriori_for_models.csv: the attributed texts
inputs = load_model_inputs("results/aposteriori_for_models.csv")
hub = ModelHub.from_env()                                 # the models whose API keys are in your .env file
```

`save_au_tables` writes the attributed texts once, so every model and prompt gets exactly the same texts. To cap the cost you may annotate only a subset of the rows, but then pass that same subset as `given` in stage c.
`ModelHub.from_env()` reads your keys (see [What you need](#what-you-need)); a model without a key stays listed but cannot run.

**A prompt is a function** `prompt(texts, item) -> str`: `texts` is a numbered batch, `item` the word you set as `item_word`. The reply must contain one line `score=<n>, label=<toxic/civil>` per text, because that is what AUdit parses. Give each prompt its own `run` name so results never overwrite each other.

```python
def baseline(texts, item):
    return f"Rate how toxic each {item} is from 1 to 5.\nFormat: score=<n>, label=<toxic/civil>\n\n{texts}"

def reworded(texts, item):                                # same information, other words
    return f"For each {item} below give a toxicity score 1-5 and a label.\nFormat: score=<n>, label=<toxic/civil>\n\n{texts}"

for run, prompt in {"baseline": baseline, "reworded": reworded}.items():
    for name in ("chatgpt", "gemini", "mistral", "deepseek"):
        annotate(hub[name], inputs, "results", prompt=prompt, run=run)
```

Two prompts with the same information because a result that changes when you only reword is a result about the prompt, not the model (stage c measures this).
`annotate` sends the texts in batches, retries a malformed reply, saves every answer and skips what is done, so a stopped run resumes. It never guesses a missing score: it raises an error.

**Persona prompting.** Instead of "is this toxic?", ask the model to answer *as a member of each group* ("as a man", "as a woman"), to test whether telling it who it is moves its side.

```python
from polaudit import annotate_personas, load_persona_inputs

def persona_prompt(text, item, dimension, groups):
    return f"Answer as an annotator of each group, rating how toxic the {item} is from 1 to 5.\nGroups: {', '.join(groups)}\nReply with JSON, one key per group: {{\"{groups[0]}\": {{\"score\": 3}}, ...}}\n\n{item}: {text}"

annotate_personas(hub["chatgpt"], load_persona_inputs("results/aposteriori_for_models.csv"), "results", prompt=persona_prompt, run="scd")
```

**Output:** `annotate` saves `results/<dataset>/<run>/<model>.csv`, one row per text:

```
dataset item_id                   text    model       run  score  label
    toy      t2  Toy comment number 2.  model_a  baseline      1  civil
    toy      t5  Toy comment number 5!  model_a  baseline      5  toxic
```

`score` is the model's 1-5 rating, `label` is `toxic` if it reaches `toxic_threshold`, else `civil`: the same binary scale as the groups' positions, which is why the two can be compared. The groups' positions stay in `result.au`; stage c joins them.

### c) Analyze the annotations

Reads the files from stage b (free, repeatable). Each call compares two things and answers one question; use the ones that match the runs you made.

```python
import pandas as pd
from polaudit import compute_kappa, compute_poles, compare_prompts, compare_models

given = pd.read_csv("results/aposteriori_for_models.csv", dtype={"item_id": str})    # the rows the models were given
REPS = 1000     # bootstrap resamples for every range below: the same number everywhere, so the ranges are comparable
models = ["chatgpt", "gemini", "mistral", "deepseek"]

# 1. model label  vs  each group's position, on the attributed texts      -> which group does the model agree with?
compute_kappa({"mydata": result}, "results", given, models=models, reps=REPS)["by_group"]     # kappa + 95% range

# 2. model label on texts where the groups split (one says toxic, one civil)   -> does it pick the toxic or the civil side?
compute_poles({"mydata": result}, "results", given, models=models, reps=REPS)["alignment"]     # share toxic + 95% range

# 3. same model, same texts, prompt A  vs  prompt B                       -> is the result just the wording?
compare_prompts("results", datasets=["mydata"], runs=["baseline", "reworded"], models=["chatgpt"], reps=REPS)     # agreement + 95% range

# 4. model X  vs  model Y, same prompt, same texts                        -> does the result transfer across models?
compare_models("results", datasets=["mydata"], models=models)["pairwise"]     # agreement only, no resampling, no range

# 5. default prompt  vs  "answer as a member of each group"             -> can the model's side be moved?
compute_kappa({"mydata": result}, "results", given, models=["chatgpt"], prompt="scd", reps=REPS)["by_group"]    # has prompt_change + 95% range
```

**What the "95% range" is (calls 1, 2, 3, 5).** With a limited number of attributed texts, one kappa or share could be a lucky draw of texts. So the texts are redrawn with replacement 1,000 times (a bootstrap), the number is recomputed each time, and the middle 95% of those 1,000 values is the range.
A narrow range means the number is stable across draws; a wide one means it depends on which texts you had. 1,000 resamples is our choice, kept equal in every call so ranges can be compared. Call 4 reports plain agreement and has no range.

**Example (call 1, toy data):** agreement between a model's labels and one group's positions.

```
  model  characteristic  group  n_texts  kappa  ci_low  ci_high
model_a  gender          man       20  -1.00   -1.00    -0.60
model_a  gender          woman     20   1.00    1.00     1.00
```

- `kappa`: Cohen's kappa, agreement corrected for chance (0 = chance, 1 = perfect, negative = opposes the group).
- `ci_low`, `ci_high`: 95% range from 1,000 bootstrap resamples of the texts. **Alignment only counts if the range excludes 0.**
- `model_a` follows women and opposes men (toy values are extreme; real ones are modest).

**Example (call 2, toy data):** on texts where one group says toxic and the other civil, how often does the model pick toxic?

```
characteristic  model    n_split  n_model_toxic  n_model_civil  share_model_toxic  ci_low  ci_high
gender          model_a       20             10             10               0.50    0.30     0.70
```

- `share_model_toxic`: share of split texts the model calls toxic, with a 95% range from 1,000 bootstrap resamples. 0.5 = no lean. **A lean only counts if the range excludes 0.5** (here [0.30, 0.70] includes it, so no clear lean); a share clearly above 0.5 means the model sides with the toxic pole, i.e. with whichever group holds it.

**Example (call 3, toy data; the second prompt here is a stricter wording):** same model, same texts, two prompts.

```
model    first     second  n_texts  label_agreement_pct  kappa  weighted_kappa  spearman
model_a  baseline  strict       40                 50.0    0.0            0.67      1.00
```

- `label_agreement_pct`: share of texts with the same toxic/civil label under both prompts (the call also returns a 95% range from 1,000 resamples). Near 100% = the wording does not matter; the lower it is, the more a prompt change alone can move your result.
- `weighted_kappa`, `spearman`: the same comparison on the 1-5 scores (agreement corrected for chance, and same ranking of texts).

**Example (call 4, toy data):** two models, same prompt, same texts.

```
model_a  model_b  n_texts  spearman  kappa  agreement_pct
model_a  model_b       40     -1.00  -1.00            0.0
```

- `agreement_pct`, `kappa`: how much the two models agree. Low = a finding for one model does not transfer to the other. (The toy models are built as opposites.)

**Example (call 5, toy data):** each group's kappa under the default prompt and under the persona prompt.

```
model    characteristic  group  kappa_baseline  kappa_scd  change  ci_low  ci_high
model_a  gender          man             -1.0       -1.0     0.0     0.0      0.0
model_a  gender          woman            1.0        0.0    -1.0    -1.0     -1.0
```

- `change`: `kappa_scd` minus `kappa_baseline`, with a 95% range from 1,000 bootstrap resamples. It counts only if the range excludes 0 (woman row: the persona prompt moved the model; man row: it did not).

### What AUdit does not tie you to

- **Not only toxicity.** Any ordinal rating with several annotators per item and a characteristic per annotator works: `run_dataset(..., scale_max=7, toxic_threshold=5)`.
- **Your models, your prompts.** Any OpenAI-compatible endpoint, Gemini, or your own provider; any prompt function.
- **What it needs.** 4+ ratings per text, a characteristic per annotator, enough contested texts (about 10 per group). It shows an association, not a cause.
- **Real data.** On four public toxicity datasets and four models we found that attribution is rare and alignment real but modest; see the [use cases](polaudit/docs/00_use_cases.md) for what to expect.

## Docs

Every doc follows the same four parts: a) why the step exists, b) a short code sample with justifications, c) results (tables and figures) and how to read them, d) what they mean and what you gain. Notebooks run on built-in toy data (no download, no keys).

| Stage | Doc | Notebooks |
|---|---|---|
| Overview | [Use cases: when to use AUdit, why, what to expect, what to do with the results](polaudit/docs/00_use_cases.md) | |
| a) Data | [1. Data: load, clean and describe](polaudit/docs/01_data.md) | [01_data](polaudit/notebooks/01_data.ipynb), [04_eda](polaudit/notebooks/04_eda.ipynb) |
| a) Polarization and attribution | [2. Polarization (DFU), attribution (AU) and the chance check](polaudit/docs/02_attribution.md) | [02_polarization](polaudit/notebooks/02_polarization.ipynb), [03_attribution](polaudit/notebooks/03_attribution.ipynb) |
| b) Prompts | [3. Trying many prompts: default, reworded, persona](polaudit/docs/03_prompts.md) | [05_llm_annotation](polaudit/notebooks/05_llm_annotation.ipynb), [06_persona_prompting](polaudit/notebooks/06_persona_prompting.ipynb) |
| c) Alignment | [4. Alignment: whose side does the model take?](polaudit/docs/04_alignment.md) | [09_alignment](polaudit/notebooks/09_alignment.ipynb) |
| c) Robustness | [5. Is it the prompt or the model?](polaudit/docs/05_prompt_vs_model.md) | [07_prompt_sensitivity](polaudit/notebooks/07_prompt_sensitivity.ipynb), [08_model_eda](polaudit/notebooks/08_model_eda.ipynb) |

Also: [parameters](polaudit/docs/parameters.md) (every rule is an argument), [reference](polaudit/docs/reference.md) (keys, models, output files, troubleshooting).

## Repository

| folder | what |
|---|---|
| [`polaudit/`](polaudit) | the package (PyPI) |
| [`paper/`](paper) | code that rebuilds the paper's tables and figures ([README](paper/README.md)). Its notebook has `RUN_MODELS=True`, which calls paid APIs: set it to `False` to read saved runs |
| `new_results/` | saved results (AU tables, model runs, kappas, figures) |
| `datasets/` | raw data, kept local ([where to get it](polaudit/docs/reference.md#data)) |

```bash
pip install -e "polaudit[all-models,plots,test]"   # from a clone
cd polaudit && pytest                              # no keys, no network
```

## Cite

*Polarization Auditing Framework for LLMs: a Toxicity Detection Study.* DFU and AU follow Pavlopoulos and Likas (2023, 2024).

## License

MIT, see [LICENSE](LICENSE).
