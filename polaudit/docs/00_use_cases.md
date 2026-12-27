# Use cases: when to use AUdit, why, and what to do with the results

## Why it exists

Language models are a regular way to annotate data: asked "is this text toxic?", a model answers in a second and for a fraction of the cost of a crowd. Those labels are then used to build datasets, to evaluate other models, and to moderate content.
Most checks of an LLM annotator ask one question, *does it agree with the human label?*, and that label is usually a majority vote or an average. For most texts that is fine, because the annotators agree.

For some texts they do **not** agree, and not because of noise: some raters say "toxic" and others say "civil". There is no single right answer there, yet the model still returns one label, so it **sides with someone**.
If we only measure agreement with the majority we never see whose side that is. AUdit measures exactly this, on the texts where it can be measured: the ones where the disagreement follows an annotator characteristic.

![A model must choose a side on a polarized text](images/polarized_case.png)

## When to use it

| Your situation | What the audit tells you |
|---|---|
| You are about to **replace or add to human annotation with an LLM** | Whether its labels follow some groups of your annotators more than others on the contested texts, before you trust them as ground truth |
| You have a **crowd-annotated dataset** and want to know where it is contested | Which annotator characteristics explain the disagreement, and how many texts that concerns (no model needed) |
| You are **choosing a model or a prompt** for labelling or moderation | Which group each candidate agrees with, and whether a difference is larger than the noise of rewording |
| You **changed a model, a prompt or a version** | Whether the alignment moved. Hosted models drift: labelling the same texts again with the same settings gave the same label in only 74% to 100% of cases in our data |
| You write **moderation or labelling guidelines** | Whose standard the model follows when annotators disagree, so the guideline can say so on purpose rather than by accident |
| You **document a dataset** | A statement of whose perspective the label reflects, and where the annotator pool is too thin to say |

Typical users: dataset builders, teams that deploy an LLM annotator or moderator, and researchers who study annotator disagreement or model bias.

## What your data needs

- **Several ratings per text on an ordinal scale** (toxicity 1 to 5, a severity score, a star rating). A text needs at least two groups with at least two ratings each, so at least **4 ratings per text**.
- **A characteristic for each rater** (gender, age, region, politics, experience, language, role: any you have).
- **Enough contested texts.** A group needs about 10 or more attributed texts to be compared (`min_au_texts`); fewer and its result is "unknown".
- Optional: API keys for the models you want to test. The analysis of your annotators alone needs none.

## What to expect

- **The attributed texts are a small part of the data.** In four public datasets only about 2% to 13% of the testable texts are attributed to a characteristic. They are few, but they are where the choice of a model matters most.
- **Some characteristics explain nothing, and that is a result.** Even a high raw rate can be mostly chance (POPQUORN occupation: 12.9% against 12.6% by chance).
- **Alignment is real but modest.** In our results 23 of 176 model-by-group kappas are clearly above chance, between 0.14 and 0.48. No model agrees strongly with a single group.
- **It depends on the dataset and the group.** One dataset (Kumar) shows most of the supported alignments; two show none.

These numbers illustrate the output and the size of effects; **they are not claims about your models.**

## What it does not tell you

- **An association, not a cause.** A model that agrees with a group is not thereby "biased against" another: the audit shows whose side it takes, you decide whether that is acceptable.
- **Not a certificate of fairness.** "No clear alignment" can come from too few texts. Read the range and the number of texts, not only the kappa.
- **Nothing about texts where raters agree,** and nothing about a characteristic you did not record. It cannot find a group your dataset does not contain.
- **No correction for many tests.** The tables hold many comparisons; look for results that repeat across models, groups or settings.

## Use cases

Each recipe says what to run, what you can expect, and what to do with the result. The code and the full explanations are in the linked docs.

**1. Do my annotators disagree along a characteristic? (no model, no key)**
Run `run_dataset` and `compute_null` ([doc 2](02_attribution.md)). *Expect:* a few percent of texts attributed, some characteristics at zero. *Do with it:* report which characteristics explain more than chance, and use the attributed texts as the contested part of your dataset; you can stop here.

**2. Which group does my LLM agree with?**
Annotate the attributed texts ([doc 3](03_prompts.md)) and run `compute_kappa` ([doc 4](04_alignment.md)). *Expect:* modest kappas for a few groups. *Do with it:* report kappa with its range for each group, and only the ranges that exclude 0 as alignment. If a model clearly follows one group, decide whether that is acceptable for your use, or whether to add annotators or prompts that represent the others.

**3. Compare several prompts.**
Run several prompts with the **same information** on the **same texts**, one of them possibly a persona prompt ([doc 3](03_prompts.md)), then `compare_prompts` ([doc 5](05_prompt_vs_model.md)). *Expect:* a rewording changes about 1.5% to 15% of labels. *Do with it:* treat that as the noise floor; an alignment difference below it is wording, not a group. Pick the prompt you will report and say it held under rewording.

**4. Compare several models.**
`compare_models` ([doc 5](05_prompt_vs_model.md)). *Expect:* different models disagree with each other more than one model disagrees with its own rewording. *Do with it:* audit each model you deploy; do not carry a finding from one model to another.

**5. Which side does a model take when groups split?**
`compute_poles` ([doc 4](04_alignment.md)). *Expect:* most models near 50% toxic on split texts, one possibly far from it (Mistral 69% on Kumar). *Do with it:* a lean toward toxic means the model sides more often with whichever group holds that pole: a reason to calibrate or to pick another model for moderation.

**6. How many texts should a group need?**
Rerun `run_dataset` with other `min_au_texts` values ([doc 2](02_attribution.md#d-what-it-means-and-what-you-gain)). *Expect:* small groups appear or vanish, the headline result holds (POPQUORN Employed from 5 to 20). *Do with it:* report your chosen minimum and say it held at the neighbors. A new minimum can bring in texts nobody has labelled yet; compare settings on the same labelled texts.

**7. Ratings other than toxicity.**
"Toxic" in the outputs means *a rating at or above the threshold*, so any ordinal scale works:

```python
result = run_dataset(spec, raw=df, scale_max=7, toxic_threshold=5)        # a 1-7 severity scale; 5 or more counts as "high"
```

Examples: an offensiveness rating, helpfulness ratings of answers, sentiment ratings of reviews. Change the word for a text in your prompt (`item_word`) and write the label names you want, but keep the reply format `score=<n>, label=<toxic/civil>` that the parser reads.
This is supported by the options of the package but **not tested on data other than toxicity** in this repository.

## A typical workflow

1. Check your data and cleaning ([doc 1](01_data.md)).
2. Find the polarized and attributed texts and check they are more than chance ([doc 2](02_attribution.md)).
3. Label the attributed texts with your prompts, rewordings and personas ([doc 3](03_prompts.md)).
4. Measure the alignment and read it ([doc 4](04_alignment.md)).
5. Check that it survives another prompt wording and another model ([doc 5](05_prompt_vs_model.md)).
6. Repeat with another `min_au_texts` to see that the result holds.

Keys, models, output files and troubleshooting: [reference](reference.md). Every rule as an argument: [parameters](parameters.md).
