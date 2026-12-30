# new_results: every saved result of the paper

Everything the analyses produced is saved here. The reproduction and the robustness checks read these files and never call a model again.
The package (`polaudit/`) and the paper scripts (`paper/`) read from several of these paths (for example `<dataset>/baseline/<model>.csv`), so folder names are fixed.

## Where to start
| you want to | open |
|---|---|
| the exact prompts sent to the models | `prompts.md`, `run_log.csv` (one row per model run: dataset, model id, temperature, number of calls) |
| the main result (kappa between a model and each annotator group) | `kappa/` (its README explains every column) |
| to check the paper's claims against a reviewer's objections (split halves, annotator noise) | `reviewer_checks/` |
| the irregularities and limits to report in the manuscript | `manuscript_notes.md` |

## Per dataset: `attitudes/`, `popquorn/`, `mhs/`, `kumar/`
The four datasets have the same layout.

| path | content |
|---|---|
| `<dataset>_au.csv` | the AU analysis of every text (DFU, which characteristics attribute the polarization, group sizes) |
| `eda/` | descriptive tables and figures of the dataset (rating distribution, groups, funnel from all texts to AU texts) |
| `baseline/<model>.csv` | the ratings the four models gave with the **default prompt** (`all_models.csv` has them side by side, `raw/` the raw replies) |
| `prompt_sensitivity/`, `prompt_sensitivity_2/` | the ratings under the two rewordings of the prompt (R1, R2) |
| `scd/` | the ratings under the persona (sociodemographic) prompt, run with ChatGPT |
| Kumar only | `kumar_au.csv` is the full AU set (6,090 text x characteristic rows); the models only saw the sample in `kumar_au_sample.csv` (342 rows, too large a dataset to query in full). `_old_sample65` is an earlier 65-row sample, kept for the record |

## Across the datasets (exploratory tables and figures)
| folder | content |
|---|---|
| `total_eda/` | rating distributions, ratings per text, toxicity of the four datasets |
| `total_dfu/` | polarization (DFU) across the datasets |
| `total_au/` | how many polarized texts are explained by who the annotators are (the AU funnel and its overlap between characteristics) |
| `au/` | `au_example.pdf`, the example figure of an AU text |
| `aposteriori_all.csv`, `aposteriori_for_models.csv` | the polarizers (text x characteristic): all of them, and the rows that were given to the models (Kumar: the sample) |
| `eda_overview_all.csv` | one table with the size of each dataset before and after cleaning |
| `framework.drawio.png` | the framework figure |

## Analyses of the model labels
| folder | question |
|---|---|
| `kappa/` | main result: agreement (Cohen's kappa) between a model and each group, with a 1,000-resample bootstrap range. `default/` = default prompt, `scd/` = persona prompt |
| `kappa_edge_cases.csv` | cells where kappa is undefined or set to 0 (a model gave one label to every text), and how each definition of kappa treats them |
| `pooled_vs_group/` | kappa against the pooled label of a text vs against each group's position |
| `poles/` | does a model side with the toxic pole or the civil pole of a split text |
| `model_comparison/`, `model_eda/` | do the models agree with each other; the shares and score distributions of their labels |
| `ablation_prompt/` | does rewording the prompt change the ratings (wording vs model) |
| `shuffling_robustness/` | exact permutation test: how often AU attribution happens by chance |

## Robustness analyses added for the review
| folder | question |
|---|---|
| `min_threshold/` | does the result change if a group needs 5, 15 or 20 polarizers instead of 10? (`summary.md`; `polarizers.csv` and `groups.csv` list the polarizers and group labels used everywhere else) |
| `reviewer_checks/` | do the supported alignments replicate in two random halves of the texts, and do they survive annotator noise? (`README.md`; parts 01 to 03; part 04 holds the two newer models, see its README) |

## Conventions
- A **polarizer** is a text x characteristic row (a text under one characteristic such as gender or age) that is polarized and attributed to that characteristic (AU).
- **Supported** means the 95% range of the bootstrap (1,000 resamples of the polarizers, seed 42) excludes 0.
- Kappa of a model that gave one label to every text is set to 0.
