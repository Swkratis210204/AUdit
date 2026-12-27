# 2. Polarization and attribution

Stage a of the audit, second half. Nothing here calls a model.

## a) Why this step

A model can only "take a side" on a text where there are sides. On most texts annotators agree, and any label that matches them is fine. So we first **find the contested texts** (polarization), and then ask **who disagrees with whom** (attribution).
Attribution is what turns "the raters disagree" into a usable reference: if the disagreement follows a characteristic, each group has a clear position (toxic or civil), and we can later ask which group the model matches.

Two ideas:

- **Polarization (DFU).** The distance from unimodality of a text's ratings: 0 when the ratings have one peak (broad agreement), larger when they have more than one.
- **Attribution (AU, a-posteriori unimodality).** Split the raters by a characteristic. If **every group on its own has one peak**, the characteristic explains the polarization: the groups disagree with each other, not inside themselves.

![The same polarized text split by gender and by age](images/concept_au.png)

In the figure, splitting by gender gives two groups with one peak each, so gender explains this text. Splitting the same raters by age leaves two groups that are still polarized, so age does not.
Run this step because it decides which texts we ask the models about, and because it tells you, without any model, which characteristics your annotators actually disagree along.

## b) Code

```python
from polaudit import Unimodality, run_dataset, compute_null

tool = Unimodality()                        # scale 1-5
tool.dfu([1, 1, 2, 5, 5, 4])                # 0.5: polarized
tool.dfu([1, 1, 2, 2, 3, 1])                # 0.0: one peak

result = run_dataset(spec, raw=df)          # spec: see doc 1. Runs DFU and the AU test for every characteristic
result.per_dimension                        # how many texts each characteristic explains
result.au                                   # the explained texts, with each group's position
compute_null({"mydata": result})["per_characteristic"]      # permutation test: more than chance?
```

What `run_dataset` does for each characteristic:

1. Computes the DFU of every text (all ratings together). DFU above `tolerance` (default 0) means polarized.
2. Splits the polarized text's ratings by group. A group needs at least `min_ratings` ratings on the text (default 2), and at least `min_groups` groups (default 2) must qualify, otherwise the text is not testable.
3. The text is **attributed** if every qualifying group is unimodal. Each group's position is its majority label against `toxic_threshold` (ties decided by the group's mean).
4. Applies the **10-text rule**: a group in fewer than `min_au_texts` attributed texts (default 10) is too weak a reference, so it is removed and the test is rerun without it. It repeats until no group is below the minimum, only two groups are left, or every group is below it (removing one would then be arbitrary).

`compute_null` asks whether a characteristic explains **more texts than chance**. It re-deals each text's ratings to its annotators in every possible way (group sizes fixed), reruns the AU test, and counts how many texts get attributed by luck. It is an exact permutation test: every assignment is used once, the observed one included, and nothing is drawn at random.
`attribution_gap` compares demographic with non-demographic characteristics with a bootstrap.

## c) Results

`result.per_dimension` (toy data, 60 texts):

```
          texts  survived (AU)  not survived  groups kept groups removed
gender       60             20            40            2              -
politics     60             20            40            2              -
age          60              0            60            2              -
```

`result.au` has one row per attributed text:

```
dimension item_id                   text  n_ratings   dfu  kept_groups                        group_label
   gender      t2  Toy comment number 2.         24  0.50  [man, woman]  {'man': 'toxic', 'woman': 'civil'}
   gender      t5  Toy comment number 5!         24  0.50  [man, woman]  {'man': 'civil', 'woman': 'toxic'}
```

`group_label` is the reference for the rest of the audit. Row 1: text t2 is polarized (DFU 0.50); men think it is toxic and women think it is civil.

`eda_tables(result)["funnel"]` shows where the texts go, per characteristic:

```
reason    texts  not polarised  too few groups  a group is not unimodal  AU  AU %
gender       60             20               0                       20  20  33.3
age          60             20               0                       40   0   0.0
```

Of the 40 polarized texts, none split cleanly by age: in each, at least one age group is still polarized. On real data (four public datasets) the same funnel looks like this, with the attributed share as the small orange part:

![What happens to the texts of each characteristic](images/au_funnel.png)

`compute_null(...)["per_characteristic"]` (toy data; the effect is planted, so chance is 0):

```
characteristic  testable  observed_attributed  observed_pct  chance_mean_pct  excess_pct   p
gender                40                   20          50.0              0.0        50.0   ~0
age                   40                    0           0.0              0.0         0.0   1.0
```

## d) What it means and what you gain

- **Attributed texts are a small part of the data, and that is expected.** In our four real datasets only about 2% to 13% of the testable texts are attributed. Most texts are not polarized, and most polarized texts are not explained by any single characteristic.
- **Zero is a result.** A characteristic with no attributed text (age in the toy data) tells you it does not explain the disagreement in this data. Do not hunt for something else to report.
- **Read the excess over chance, not the raw rate.** A characteristic can attribute texts by accident. In Kumar, race attributes 11.7% of texts against 8.0% by chance (excess +3.7 points, p = 5e-27): clearly more than chance. In POPQUORN, occupation attributes 12.9% against 12.6%: a high rate that is almost all chance.
  With few texts a p-value can be large even for a real +2 point effect (MHS age, p = 0.083): that is "not enough evidence", not "no effect". These p-values are not corrected for the number of characteristics tested, so treat one just under 0.05 as suggestive.
- **The 10-text rule changes what exists, not the story.** In POPQUORN raising the minimum from 5 to 20 removes groups (Homemaker, then Student and Unemployed, and so on), but the main alignment result (Employed) held across 5 to 20. Report your result at your chosen minimum and check the neighbors:

```python
for minimum in (5, 10, 15, 20):
    r = run_dataset(spec, raw=df, min_au_texts=minimum)
    print(minimum, r.per_dimension[["survived (AU)", "groups kept", "groups removed"]])
```

What you gain: the list of texts and groups the rest of the audit stands on, and an honest statement of which characteristics, if any, your annotators disagree along. If you only want to study your annotators, you can stop here.

**Notebooks:** [02_polarization.ipynb](../notebooks/02_polarization.ipynb), [03_attribution.ipynb](../notebooks/03_attribution.ipynb) · **Previous:** [1. Data](01_data.md) · **Next:** [3. Trying many prompts](03_prompts.md)
