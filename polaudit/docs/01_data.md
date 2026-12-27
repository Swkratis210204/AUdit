# 1. Data: load, clean and describe

Stage a of the audit, first half. Nothing here calls a model.

## a) Why this step

Every later number (which texts are polarized, whose side a model takes) depends on one table of ratings and on how its raw values become groups. If that table is thin, or the cleaning silently drops half of an annotator group, the audit is about the table and not about the model.
So before measuring anything we load the data, clean it with rules we can read, and **look at what is left**. Run this step first, every time, on every dataset.

What we care about here:

- **Is the table in the right shape?** One row per rating, with a column for every annotator characteristic.
- **What did the cleaning cost?** How many ratings and texts were lost, and why.
- **Are there enough ratings per text and per group?** Texts with few ratings, and groups with few annotators, give weak evidence later.

## b) Code

The input is a long table: one row per rating, so the same text appears once per annotator (toy data):

| item_id | text | rating | annotator | gender | politics | age |
|---|---|---|---|---|---|---|
| t1 | Toy comment number 1. | 4 | a0 | m | left | young |
| t1 | Toy comment number 1. | 2 | a6 | m | right | young |
| t1 | Toy comment number 1. | 1 | a18 | f | right | young |

`item_id`, `text` and `rating` are required. Every annotator characteristic you want to test is a further column holding the raw value. `annotator` is optional (set `annotator_column` in the spec if you have it).

Describe the table once with a `DatasetSpec`:

```python
from polaudit import DatasetSpec, run_dataset, eda_tables, save_eda

spec = DatasetSpec(
    name="mydata",
    load=lambda root: df,                                    # any function returning the table
    dimensions={                                             # characteristic -> (column, raw value -> group)
        "gender":   ("gender",   {"m": "man", "f": "woman"}),
        "politics": ("politics", {"l": "left", "r": "right"}),
        "age":      ("age",      lambda s: s.map(lambda a: "young" if a < 40 else "old")),   # a function works for numbers
    },
    scale_max=5,                                             # ratings run from 1 to 5
    toxic_threshold=3,                                       # a rating of 3 or more is "toxic"
    prefilter=lambda t: t[t["rating"].notna()],              # optional, applied before the cleaning
)
result = run_dataset(spec, raw=df)
print(result.describe())
tables = eda_tables(result)           # nothing is saved; save_eda(result, "eda_mydata") writes csv and png
```

- **`dimensions`** names the characteristics to test and turns raw codes into readable groups. A raw value you do not list (say "prefer not to say") is **dropped**, so only groups you chose are compared. A rating with a dropped value in *any* characteristic is removed.
- **`scale_max`** is needed because polarization is measured on the histogram of ratings ([doc 2](02_attribution.md)).
- **`toxic_threshold`** gives models and annotators one shared binary label: at or above it is "toxic", below is "civil".
- **`prefilter`** is the place for your own rules (for example "at least 4 ratings per text").
- `run_dataset` also runs the polarization and attribution analysis of [doc 2](02_attribution.md); here we only look at the cleaning and the description.

Four public datasets come as ready-made specs (`get_spec("kumar")`, `"popquorn"`, `"mhs"`, `"attitudes"`); their raw files are not shipped, see [reference](reference.md#data).

## c) Results

`result.describe()` reports the cleaning (toy data):

```
ratings 1,440 -> 1,440 | items 60 -> 60
ratings with a removed value, per dimension: {'gender': 0, 'politics': 0, 'age': 0}
ratings left per item: {24: 60}
```

- Line 1: ratings and texts before and after cleaning. Nothing was lost here; on real data a drop shows what cleaning cost.
- Line 2: ratings dropped per characteristic because the value was not in your mapping.
- Line 3: `{ratings per text: number of texts}`. `{24: 60}` means all 60 texts have 24 ratings.

`eda_tables(result)` returns seven tables. The two that matter most:

```
overview                                                  all texts      AU texts
texts                                                            60            40
ratings per text (min / median / max)                  24 / 24 / 24  24 / 24 / 24
ratings called toxic %                                         50.0          50.0
polarised texts %                                              66.7         100.0
mean DFU                                                      0.485         0.728

groups                  ratings  mean rating  toxic %  AU ratings  AU toxic %
gender   man                720         3.04     50.0         240        50.0
         woman              720         3.00     50.0         240        50.0
```

The others are `preprocessing` (each cleaning step), `rating_distribution`, `funnel` ([doc 2](02_attribution.md)), `au_labels` (each group's position on attributed texts) and `text_length`.

## d) What it means and what you gain

| You see | It means | What to do |
|---|---|---|
| Many ratings with a removed value | Your mapping excludes many annotators, so the groups you compare are a subset of the crowd | Check the mapping for missing codes; if exclusions are intended, say so when you report |
| Few ratings per text (min below 4) | Texts cannot form two groups with two ratings each, so they can never be attributed | Use a `prefilter`, or accept that those texts are out of scope |
| A group with few ratings | Its position on a text rests on a handful of people | Expect "unknown" for that group later, not "no alignment" |
| `ratings called toxic %` far from 50 | A skewed label set, where plain agreement flatters a model that always says the common label | Nothing to fix: this is why the audit uses kappa ([doc 4](04_alignment.md)) |
| `AU texts` much smaller than `all texts` | Normal: only the contested texts matter, and most are not polarized | Continue to [doc 2](02_attribution.md) |

What you gain: a table you trust and a short statement you can publish alongside the audit ("N ratings, M texts, groups G, K ratings dropped because...").

**Notebook:** [01_data.ipynb](../notebooks/01_data.ipynb) and [04_eda.ipynb](../notebooks/04_eda.ipynb) · **Next:** [2. Polarization and attribution](02_attribution.md)
