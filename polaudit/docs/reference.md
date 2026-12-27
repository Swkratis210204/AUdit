# Reference

Look-up page: installing, data files, saved files, API keys, models, prompt rules, and what to do when something fails.
For how the audit works, start with the [README](../../README.md) and the [docs](00_use_cases.md). Every setting is listed in [parameters](parameters.md).

- [Install](#install) · [Data](#data) · [Datasets](#datasets) · [Saved files](#saved-files)
- [API keys](#api-keys) · [Choosing models](#choosing-models) · [Prompt rules](#prompt-rules)
- [Running and checking](#running-and-checking) · [Persona prompting](#persona-prompting) · [Agreement measures](#agreement-measures)
- [Reproducibility](#reproducibility) · [Troubleshooting](#troubleshooting) · [Package layout](#package-layout) · [Known limits](#known-limits)

---

## Install

Needs Python 3.9 or newer.

```bash
cd polaudit
python -m venv .venv                 # optional but recommended
.venv\Scripts\activate               # Windows   (Linux/macOS: source .venv/bin/activate)
pip install -e ".[all-models,test]"
```

`-e` means the code in `src/` is used directly, so your changes take effect. Extras:

| extra | installs | needed for |
|---|---|---|
| `openai` | `openai` | ChatGPT, Mistral, DeepSeek, and Llama through Ollama (they all use the OpenAI client) |
| `gemini` | `google-genai` | Gemini |
| `oci` | `oci` | Grok on Oracle OCI (off by default) |
| `all-models` | the three above | every model |
| `plots` | `matplotlib` | figures |
| `test` | `pytest` | running the tests |

The base install (`numpy`, `pandas`, `scipy`, `ndfu`, `tqdm`) is enough for the analysis of your annotators. If you call a model without its extra, you get an import error: install the extra and try again.

**Notebooks.** Pick a kernel whose Python has the package. For a virtual environment, register it once:

```bash
pip install ipykernel
python -m ipykernel install --user --name polaudit
```

## Data

The raw datasets are **not** in the repository (some are hundreds of MB). Each file `src/polaudit/datasets/<name>.py` says where its loader looks.
`find_root()` looks for a folder called `datasets`, starting in the working folder and going up. To point somewhere else, set the environment variable `POLAUDIT_ROOT`.

| dataset | file the loader reads | source |
|---|---|---|
| POPQUORN | `<root>/datasets/popquorn/popquorn.csv` | the POPQUORN release |
| Kumar et al. | `<root>/datasets/kumar/toxicity_ratings.json` (about 434 MB) | the Kumar et al. toxicity ratings release |
| Measuring Hate Speech | `<root>/datasets/mhs/train.parquet` if it exists, **otherwise downloaded** from Hugging Face (`ucberkeley-dlab/measuring-hate-speech`) | Hugging Face |
| Attitudes | `<root>/datasets/attitudes/attitudes_embedded.csv`, or the path in `POLAUDIT_ATTITUDES_FILE` | the Attitudes data. Despite the `.csv` name, the file is a pickled `DataFrame` read with `pandas.read_pickle` |

Only open pickle files from sources you trust. Annotating with models needs **no** raw dataset: it reads the file written by the first stage (`aposteriori_for_models.csv`).

## Datasets

| name | texts | scale | "toxic" means | characteristics |
|---|---|---|---|---|
| `popquorn` | 1,500 | 1-5 | 3 or more | gender, race, age, education, occupation |
| `attitudes` | 626 tweets | 1-5 (`toyou`) | 3 or more | gender, race, age, politics, traditionalism |
| `mhs` | Measuring Hate Speech comments | 1-3 (`hatespeech`: No, Unclear, Yes) | Yes | gender, age, ideology |
| `kumar` | 107,620 comments, 5 ratings each | 1-5 | 3 or more | gender, race, age, politics, religion |

Age is grouped the same way everywhere: `gen z`, `millenial`, `gen x+` (the spelling "millenial" is the one used in the data and the paper). A rating whose value the spec removes (for example "Non-binary" in POPQUORN gender) is dropped before the analysis.
`SPECS` is a dict `{name: DatasetSpec}`; `get_spec(name)` looks one up.

**Your own dataset** is one `DatasetSpec` with a loader that returns one row per rating: see [1. Data](01_data.md). A mapping is a dict (a value not in it is dropped) or a function from a column to a column. For example, to group a numeric age:

```python
"age": ("age", lambda s: pd.cut(pd.to_numeric(s, errors="coerce"), [0, 24, 44, 120],
                                labels=["gen z", "millenial", "gen x+"]).astype(object)),
```

To use a spec by name, add it to `SPECS` (`SPECS["mine"] = spec`). To make it permanent, add a module like the ones in `datasets/` and list it in `datasets/__init__.py`.

## Saved files

`save_au_tables(tables, folder)` writes:

| file | content |
|---|---|
| `<name>/<name>_au.csv` | the attributed texts of one dataset |
| `aposteriori_all.csv` | all datasets together |
| `<name>/<name>_au_sample.csv` | a sample of a large dataset, if you ask for one |
| `aposteriori_for_models.csv` | the texts to give to the models |

One row is **one text in one characteristic**: `row_id`, `dataset`, `dimension`, `item_id`, `text`, `n_ratings`, `dfu`, `toxic_pole`, `kept_groups`, `group_sizes`, `group_label` (the last three are JSON). A text explained by two characteristics has two rows.
`read_au_csv` reads these files and turns the JSON columns back into lists and dicts.

**Samples of large datasets.** Kumar has far more attributed texts than the others together, so only a sample goes to the models.
With `method="cover"` the sample is the smallest set of texts in which every group of every characteristic appears at least `k` times (fixed `seed`, so the same input gives the same file). With `method="random"` it is `n` random texts per characteristic.
A cover sample is not proportional: use it to make sure every group is seen, not to estimate how common something is. If you give the models only a sample, pass that same sample as `given` when you compute alignment.

```python
save_au_tables(
    {name: r.au for name, r in results.items()}, "results",
    exclude_for_models=("kumar",),                   # kumar sends its sample, not its full table
    sample={"kumar": {"method": "cover", "k": 10, "seed": 42, "dimensions": list(SPECS["kumar"].dimensions)}},
)
```

## API keys

Keys are read from environment variables first, then from the first `.env` file found in the working folder or any folder above it.

```bash
copy .env.example .env          # Linux/macOS: cp .env.example .env
```

Fill in the values. **Never commit `.env`** (it is in `.gitignore`).

| model | variable | notes |
|---|---|---|
| ChatGPT | `chat_api` | an OpenAI API key |
| Gemini | `gemini_key` | a Google AI Studio key |
| Mistral | `mistral_key` | a Mistral API key |
| DeepSeek | `deepseek_key` | a DeepSeek API key |
| Llama | none | runs on your computer through [Ollama](https://ollama.com): install it, run `ollama pull llama3:8b`, leave it running |
| Grok (off by default) | `OCI_KEY`, `OCI_CONFIG`, `COMPARTMENT_ID`, `MODEL_ID` | Oracle OCI; a value starting with `@` is read from that file |

Prefer other names (for example `OPENAI_API_KEY`)? Put `CHATGPT_API_KEY_ENV=OPENAI_API_KEY` in `.env` and the model looks the key up under that name.

Check what is set, without calling any model:

```python
hub = ModelHub.from_env()
hub.available()     # models that can be called
hub.missing()       # {'gemini': 'gemini_key is not set', ...}
```

A model with a missing key stays in the list and raises `gemini_key is not set (looked in the environment and in <path>)` only when you call it.

## Choosing models

Keys do not choose the models. They only decide which chosen models can run. `ModelHub.from_env()` picks models in this order:

1. names in the code: `ModelHub.from_env(["chatgpt", "gemini"])`;
2. otherwise `POLAUDIT_MODELS=chatgpt,gemini` in `.env` or the environment;
3. otherwise every enabled model in `DEFAULT_CONFIGS`: `chatgpt`, `llama`, `gemini`, `mistral`, `deepseek` (not `grok`).

An unknown name raises an error that lists the known ones. Use `hub["chatgpt"]` for one model, or loop over `hub`.

**Defaults** (`DEFAULT_CONFIGS` in `models.py`):

| name | model id | endpoint | temperature | max tokens |
|---|---|---|---|---|
| `chatgpt` | `gpt-4o-mini` | OpenAI | 0 | 256 |
| `deepseek` | `deepseek-chat` | `https://api.deepseek.com` | 0 | 256 |
| `mistral` | `open-mistral-7b` | `https://api.mistral.ai/v1` | 0 | 256 |
| `gemini` | `gemini-2.5-flash` (thinking off) | Google GenAI | 0 | 512 |
| `llama` | `llama3:8b` | `http://localhost:11434/v1` (Ollama) | 0, retried higher after a refusal | 256 |

**Change a setting without touching the code**, with variables in `.env`:

```
GEMINI_MODEL=gemini-2.5-pro
LLAMA_BASE_URL=http://localhost:11434/v1
MISTRAL_TEMPERATURE=0
DEEPSEEK_MAX_TOKENS=512
CHATGPT_API_KEY_ENV=OPENAI_API_KEY
```

The supported endings are `_MODEL`, `_BASE_URL`, `_API_KEY_ENV`, `_TEMPERATURE`, `_MAX_TOKENS`.

**Add a model.** Anything with an OpenAI-style chat API (Together, Groq, vLLM, an Ollama model, ...) only needs a config:

```python
from polaudit import ModelConfig, ModelHub

configs = {"qwen": ModelConfig("qwen", "openai_compatible", "qwen2.5:7b-instruct",
                               api_key_env=None, base_url="http://localhost:11434/v1")}
hub = ModelHub.from_env(["qwen"], configs=configs)
```

`ModelConfig` also has `retries` (how many times to try a failed call; rate-limit errors wait longer), `retry_temperatures` and `reply_pattern` (retry at a higher temperature until the reply matches; used for Llama refusals) and `request_extra` (options for one provider).
A provider with its own API (not OpenAI-style) needs a small class in `models.py`, next to `Gemini` and `OCI`.

## Prompt rules

**You always write the prompt**, as a function. The package has no hidden prompt, so what was sent is exactly what you wrote.

```python
def my_prompt(texts, item):
    return f"""Analyze the following {item}s for toxicity.
Return ONLY the score (1-5) and label (toxic/civil) for each {item} in this format:
score=<1-5>, label=<toxic/civil>

The label must follow from the score: a score of 1 or 2 is civil, a score of 3, 4 or 5 is toxic.

{item.capitalize()}s:
{texts}"""
```

- `texts` is the batch, already numbered (`1. ...`, `2. ...`), so answers can be matched to texts.
- `item` is the word for a text (`"tweet"`, `"comment"`, ...), set by `item_word` in the spec. Override it with `annotate(..., item_words={"kumar": "post"})`.
- Return the whole text sent to the model.

**The reply format is fixed.** The parser reads one line per text in the form `score=<n>` and ignores any label the model wrote. Your prompt must ask for one such line per text, in the order of the texts. The label is always worked out from the score (1-2 civil, 3-5 toxic), so the two never disagree. A reply without a valid score counts as unusable.

**The run name is the condition, not the prompt.** Saved batches are resumed per run name. If you change the prompt and run `baseline` again, the batches already saved are skipped and only the missing ones use the new prompt, so two prompts would end up in one run.
Give every prompt its own run name. To redo a run with a new prompt, delete its folder (`<dataset>/baseline/`) first. The raw file always keeps the exact prompt of every batch.

## Running and checking

```python
annotate(model, inputs, out_dir, prompt, run="baseline", batch_size=10, parse_retries=2,
         limit=None, datasets=None, item_words=None, scale_max=5, toxic_threshold=3, show_progress=True)
```

| argument | meaning |
|---|---|
| `model` | one `Model` from the hub |
| `inputs` | `{dataset: table with item_id, text}`, from `load_model_inputs(path)` |
| `out_dir` | where the dataset folders go (for example `results/`) |
| `prompt` | your function `prompt(texts, item)` |
| `run` | the name of this prompt or condition; results go to `<dataset>/<run>/` |
| `limit` | only the first N texts of each dataset: a **pilot** |
| `datasets` | which datasets to run (default: all in `inputs`) |
| `batch_size` | texts per model call |
| `parse_retries` | how many times a batch with the wrong number of scores is asked again before the run stops |
| `scale_max`, `toxic_threshold` | the scale and the cut-off (5 and 3 by default) |
| `show_progress` | show the progress bar |

`annotate` sends texts in batches (10 by default; a batch never mixes datasets) to **one model on one dataset at a time**, so a problem shows where it happens. Loop over `hub` to run all models.

**What is saved:**

```
results/
  run_log.csv                          one line per pass: model, exact model id, settings, time, status
  <dataset>/
    <run>/
      <model>.csv                      one row per text: dataset, item_id, text, model, run, score, label
      all_models.csv                   the models side by side
      raw/<model>.raw.jsonl            every prompt and reply, batch by batch (the source of truth)
```

The `<model>.csv` is rebuilt from the saved batches, never from the current input, so it always matches what was asked.

**Stopping and resuming.** A run that stops (error, interrupt, lost connection) keeps every finished batch. Run the same call again with the same `run` and it continues at the first missing batch. If the saved batches do not match the current input, it refuses: use another run name or delete the folder.
**A batch that cannot be parsed** (not exactly one score per text) is asked again `parse_retries` times. If it still fails, the run stops with an `AnnotationError`, and the reply stays in the raw file so you can read it.

**Look at a run:**

```python
from polaudit import ensemble, inspect_run, progress, collect_runs

inspect_run(out_dir, "chatgpt", "baseline")             # per dataset: texts, mean score, share called toxic, batches asked again / not parsed
ensemble(out_dir, "popquorn", "baseline")               # the models side by side (also written to all_models.csv)
progress(inputs, out_dir, hub.names, run="baseline")    # texts with a saved score, per dataset and model
collect_runs(out_dir, "baseline")                       # every saved row of a run in one table
```

After a model finishes check that: `texts` is what you expect; `mean score` and `toxic %` are plausible (all 1s or all 5s means the model ignores the prompt); and `batches asked again` and `batches not parsed` are 0 or small.

**A good order:** run a pilot first (`limit=10`, `run="baseline_pilot"`: one call, almost free), look at the table, then do the full run.
**Cost and time.** Cloud models take about a second per batch of 10. A local model is much slower if it does not fit in GPU memory: `llama3:8b` on a 4 GB GPU runs partly on the CPU, takes several seconds per batch, and each refusal retried at a higher temperature costs another call.

**Same texts, another prompt.** To test wording on a subset, annotate the same random subset in its own run, and compare it to the baseline on those texts (see [5. Is it the prompt or the model?](05_prompt_vs_model.md)):

```python
from polaudit import sample_inputs

subset = sample_inputs(inputs, 50, seed=42)        # the same n and seed always give the same texts
annotate(model, subset, out_dir, prompt=other_prompt, run="prompt_sensitivity")
```

The baseline is not asked again: its file already has these texts.

## Persona prompting

Each attributed text comes with the groups of one characteristic (gender: man, woman). The model is asked **once per (text, characteristic)** to rate the text as a person of **each** of those groups, and the answers are kept together. The same text under gender and under age is two separate calls, each with only its own groups.

```python
from polaudit import annotate_personas, load_persona_inputs, inspect_personas, collect_persona_runs, sample_inputs

scd_inputs = load_persona_inputs("results/aposteriori_for_models.csv")     # one row per (text, characteristic) with its groups
scd_inputs = sample_inputs(scd_inputs, 20, seed=42)                        # optional: a pilot of 20 rows per dataset
annotate_personas(model, scd_inputs, out_dir, prompt=scd_prompt, run="scd_pilot", seed=42, datasets=["popquorn"])
```

| argument | meaning |
|---|---|
| `prompt` | your function `prompt(text, item, dimension, groups) -> str`; `groups` are the groups in the order to show them |
| `run` | the name of the run, e.g. `scd`. Use another name for a pilot or a changed prompt |
| `seed` | fixes the order in which the groups of a text are listed (a seeded shuffle that depends only on the seed and the text) |
| `limit`, `datasets` | as in `annotate` |
| `max_attempts`, `first_max_tokens` | a reply without a valid score for every group is asked again with a bigger token budget (200, 400, ...) |

**The reply** must be JSON with one key per group, written exactly as shown, and a score 1 to 5 for each, for example `{"woman": {"score": 4, "label": "toxic"}, "man": {"score": 2, "label": "civil"}}`. Code fences around it are fine. The label always follows from the score.
After `max_attempts` the run stops with an `AnnotationError` and the reply stays in the raw file.

**What is saved** in `<dataset>/<run>/`: `<model>.csv` (one row per text and characteristic: `dataset, item_id, dimension, text, model, run, personas`) and `raw/<model>.raw.jsonl` (one line per call: the prompt, the group order, the reply, the parsed answer, the attempts, a timestamp).
`personas` is a JSON list in the order the groups were shown, for example `[{"as": "woman", "score": 4, "label": "toxic"}, {"as": "man", "score": 2, "label": "civil"}]`. Nothing from the human annotators is saved here.

**Long form for comparisons.** `collect_persona_runs(out_dir, "scd")` gives one row per dataset, model, text, characteristic and group (`group`, `position` in the prompt, `score`, `label`). Join it to the baseline on `item_id` and `model`, and to the human group labels on `(dataset, item_id, dimension, group)`.
Inside one characteristic, the agreement of the human groups with the model personas is a group-by-group matrix; the diagonal says whether a persona reproduces its own group.

**Check a model:** `inspect_personas(out_dir, "chatgpt", "scd")` shows per dataset the texts, the groups rated, the mean score, the share called toxic, and the calls asked again or incomplete. If the seed changed since the run started, it refuses and asks for a new run name.

**A limit.** All groups are rated in one answer, so the ratings can influence each other (a model may give the same score to both). This comes from the design. A single-persona prompt on a subset is the way to measure it.

## Agreement measures

For any two sets of ratings of the same texts (two prompts of one model, two models, a model and a group of people). 1 is perfect agreement, 0 is no more than chance, missing values are left out:

```python
from polaudit import cohen_kappa, weighted_kappa, spearman

weighted_kappa(scores_a, scores_b)        # scores 1-5: a big disagreement counts more than a small one
cohen_kappa(labels_a, labels_b)           # labels such as "toxic" / "civil", corrected for chance agreement
spearman(scores_a, scores_b)              # do the two sets put the texts in the same order?
```

Report the plain share of equal labels next to the label kappa, and use the weighted kappa and `spearman` for scores. When almost every text has the same label (as in MHS), the label kappa can fall to 0 even if 95% of labels agree, because chance agreement is already very high.

## Reproducibility

- **The attribution analysis has no randomness.** The only random steps are samples (they take a fixed `seed`) and the bootstrap ranges (fixed `seed`, 42 by default).
- **Everything sent and received is saved.** `raw/<model>.raw.jsonl` has the exact prompt, the reply, the parsed scores, the number of attempts and a timestamp for every batch.
- **Every pass is logged.** `run_log.csv` records time, run, dataset, model, provider, **exact model id**, temperature, token limit, prompt name, item word, batch size, number of texts and batches, batches resumed, model calls, seconds and status. Cloud models can change behind the same name, so the log is the record of what was used. The prompt function's name is saved as `prompt_version`.
- **Temperature is 0 by default**, but a hosted model can still answer differently on different days. The raw files are the record of what you got.
- **Write the prompts down.** `save_prompts(path, {title: prompt})` writes the exact wording of each prompt to one file (it replaces only its own sections), so you can quote it.
- **The group order in persona prompting is seeded** (`seed`, default 42) and saved with every answer.
- **Do not mix prompts in one run** (see [Prompt rules](#prompt-rules)).
- To reproduce numbers exactly, pin your environment: `pip freeze > requirements.txt`.

## Troubleshooting

| what you see | cause and fix |
|---|---|
| `ModuleNotFoundError: polaudit` in a notebook | the notebook's Python does not have the package. Pick the right kernel, or run `pip install -e .` in that Python |
| `TypeError: annotate() got an unexpected keyword argument ...`, or a function that "does not exist" after you edited the code | the kernel loaded the package before the change. **Restart the kernel** and run the setup cell again |
| `NameError: name 'all_models' is not defined` | the setup cell has not been run in this kernel. Run it first |
| `chat_api is not set (looked in ...)` | the key is missing. Add it to `.env` or set the variable; `hub.missing()` lists what is missing |
| `ModuleNotFoundError: openai` (or `google`) | the extra is not installed: `pip install -e ".[all-models]"` |
| `FileNotFoundError: Could not find a folder containing 'datasets'` | run from inside the repository, set `POLAUDIT_ROOT`, or pass your table with `run_dataset(spec, raw=df)` |
| `AnnotationError: ... expected 10 scores, received 9` | the reply did not have one `score=<n>` line per text. Open it in `raw/<model>.raw.jsonl`; usually the prompt must be stricter, or the model adds text around the scores |
| `AnnotationError: saved batch N holds other texts than the input` | the input changed since the run started. Use a new `run` name |
| `AnnotationError: ... no valid score for every group of [...]` (persona) | the reply was cut off, not JSON, or missed or renamed a group. Open it in `raw/<model>.raw.jsonl`; the prompt must ask for the groups exactly as written |
| `AnnotationError: the saved groups of ... are in another order` (persona) | the seed or the groups changed since the run started. Use the same seed, or a new `run` name |
| Llama is very slow, or a request ends with HTTP 500 | the model does not fit in GPU memory, a refusal is being retried, or you stopped the cell (Ollama logs a stopped client as a 500). About 10 texts every few seconds is normal |
| Ollama connection refused | start Ollama and run `ollama pull llama3:8b` |
| a model's results look odd (all 5s) | read its raw replies; it may ignore the prompt. Scores are saved as the model gave them |

## Package layout

```
polaudit/
  README.md                     the PyPI readme
  docs/                         the docs (00 use cases, 01 to 05 one per stage), this reference and the parameters
  notebooks/                    runnable notebooks, all on the built-in toy dataset
  src/polaudit/
    unimodality.py              DFU and the AU rule with the 10-text rule (Unimodality, PrunedAU)
    spec.py, datasets/          DatasetSpec and the four public datasets
    pipeline.py, export.py      clean, run_dataset, DatasetResult; save_au_tables
    sampling.py, utils.py       samples of attributed texts; small helpers
    models.py, env.py           ModelConfig, Model, ModelHub, providers; the .env file
    prompts.py, scoring.py      the prompt objects and their parsers
    annotation.py               annotate, ensemble, inspect_run, collect_runs
    persona_annotation.py       persona prompting
    agreement.py                cohen_kappa, weighted_kappa, spearman
    eda.py, eda_dataset.py      describing a dataset
    attribution_bootstrap.py    attribution rates and the bootstrap gap
    shuffling_robustness.py     the chance baseline (exact permutation test)
    kappa_groups.py             kappa between a model and each group, with bootstrap ranges
    persona_kappa.py, poles.py  persona alignment; alignment with the toxic and the civil pole
    names.py                    dataset and model names, order and colours
    prompt_sensitivity.py       compare_prompts
    model_eda.py                how each model uses the scale and its share of toxic labels
    model_comparison.py         compare_models
    toy.py                      the toy dataset and stand-in models
  tests/                        tests with stand-in models (no keys, network or credits)
```

The code of the paper (LaTeX tables, figures, the analyses with the paper's counts) is in the repository folder `paper/`.

**Tests.** `pip install -e ".[test]"` then `pytest`. They use stand-in models, so they need no keys, no network, and cost nothing.

## Known limits

- **The reply format of `annotate` is fixed** (`score=<n>` per line). The prompt is yours, the parser is not.
- **The labels are `toxic` and `civil`.** The rest of the package depends on those two words.
- **`annotate` runs one model on one dataset at a time**, on purpose, so a problem shows where it happens.
- **Key variable names** (`chat_api`, `gemini_key`, ...) are historical. Rename them with `<NAME>_API_KEY_ENV`.
- **Persona prompting** rates all groups of a characteristic in one call, so the personas can influence each other, and its reply format is fixed (JSON keyed by group). The older `score_texts` and `score_personas` (in `polaudit.scoring`) save no files.
- **The Attitudes loader reads a pickle** from a fixed location (or `POLAUDIT_ATTITUDES_FILE`); the other loaders need the files listed in [Data](#data).
