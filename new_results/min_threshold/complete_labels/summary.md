# Minimum polarizers per group: all polarizers labelled by the four models

Scope: default prompt only. **The persona (prompt invariance) results are out of scope** and were not recomputed. Everything below is new; no earlier file was changed.

**Status: Kumar is not yet complete** (Mistral's rate limit); the Kumar rows of the tables below are provisional and the comparison with the previous results is only valid for Attitudes, POPQUORN and MHS until the run finishes.

## 1. Polarizers without saved default-prompt labels (all four models)

A polarizer row (text x characteristic) counts as unlabelled when its text has no saved label from at least one model. The counts are the same for all four models (the saved labels covered the same texts). The texts of a setting are not new texts in the other settings, so the distinct total is smaller than the sum.

| dataset | minimum | polarizer rows | rows without labels | distinct texts without labels |
|---|---|---|---|---|
| Attitudes | 5 | 56 | 6 | 6 |
| Attitudes | 10 | 51 | 0 | 0 |
| Attitudes | 15 | 51 | 0 | 0 |
| Attitudes | 20 | 56 | 6 | 6 |
| POPQUORN | 5 | 175 | 9 | 9 |
| POPQUORN | 10 | 183 | 0 | 0 |
| POPQUORN | 15 | 169 | 4 | 4 |
| POPQUORN | 20 | 195 | 51 | 51 |
| MHS | 5 | 110 | 5 | 5 |
| MHS | 10 | 105 | 0 | 0 |
| MHS | 15 | 93 | 1 | 1 |
| MHS | 20 | 93 | 1 | 1 |
| Kumar | 5 | 6090 | 5646 | 4869 |
| Kumar | 10 | 6090 | 5646 | 4869 |
| Kumar | 15 | 6090 | 5646 | 4869 |
| Kumar | 20 | 6090 | 5646 | 4869 |

Distinct texts to label per dataset (union over the four settings): Attitudes 6, POPQUORN 64, MHS 6, Kumar 4,869; total 4,945. The list of ids is `../missing_polarizers.csv` (per dataset, setting and characteristic) and `../missing_texts.csv` (with the text).

Kumar note: its labelled set was a 342-row sample (stratified by group). All 6,090 Kumar polarizers at every setting are now labelled, so the 'complete' Kumar results use all polarizers, which differs from the paper's sample; the sample-based results are kept in `kappa_complete.csv` (variant `sample_of_paper`) for reference.

## 2. How the new labels were made

Same machinery as the saved labels: `polaudit.annotate` with the `baseline_prompt` of `paper/notebooks/Datasets.ipynb` (unchanged), the default model settings of `polaudit/models.py` (ChatGPT gpt-4o-mini, DeepSeek deepseek-chat, Mistral open-mistral-7b: temperature 0, max tokens 256; Gemini gemini-2.5-flash: temperature 0, max tokens 512, thinking budget 0), one user message and no system prompt, 10 texts per call, the word of each dataset (tweet / text / comment / comment), the keys of `.env`. The time of each call (UTC) is in the raw files `../new_labels/<model>/<dataset>/<run>/raw/*.jsonl` and in `new_labels_timestamps.csv` (one row per label). `run_log.csv` of each model folder holds the settings. The scripts are `../labels_step2_run.py` (calls) and `../labels_step3_analysis.py`.

| model | run | batches (calls of 10 texts) | batches asked again | batches not parsed | first call (UTC) | last call (UTC) |
|---|---|---|---|---|---|---|
| chatgpt | drift | 20 | 0 | 0 | 2026-12-24T12:46:40+00:00 | 2026-12-24T12:47:27+00:00 |
| chatgpt | missing | 496 | 0 | 0 | 2026-12-24T12:47:29+00:00 | 2026-12-24T13:07:50+00:00 |
| deepseek | drift | 20 | 0 | 0 | 2026-12-24T12:46:36+00:00 | 2026-12-24T12:46:52+00:00 |
| deepseek | missing | 496 | 0 | 0 | 2026-12-24T12:46:53+00:00 | 2026-12-24T12:53:39+00:00 |
| gemini | drift | 20 | 0 | 0 | 2026-12-24T12:46:36+00:00 | 2026-12-24T12:46:47+00:00 |
| gemini | missing | 496 | 0 | 0 | 2026-12-24T12:46:48+00:00 | 2026-12-24T12:51:29+00:00 |
| mistral | drift | 20 | 0 | 0 | 2026-12-24T12:46:37+00:00 | 2026-12-24T12:55:09+00:00 |
| mistral | missing | 88 | 0 | 0 | 2026-12-24T12:56:40+00:00 | 2026-12-24T13:39:11+00:00 |

## 3. Drift check

50 already-labelled polarizers per dataset (minimum 10, seed 42; Attitudes has only 41, all taken), labelled again with the same settings. Each text was asked in a batch with different neighbours than the first time (batches of 10 are made from the sample, not from the original order), so part of the difference may come from the batch context and not only from the model.

| dataset | model | texts | same label % | same score % | Spearman (scores) | mean abs score difference |
|---|---|---|---|---|---|---|
| Attitudes | chatgpt | 41 | 90.2 | 58.5 | 0.79 | 0.439 |
| Attitudes | deepseek | 41 | 87.8 | 78.0 | 0.9 | 0.244 |
| Attitudes | gemini | 41 | 75.6 | 51.2 | 0.647 | 0.707 |
| Attitudes | mistral | 41 | 87.8 | 63.4 | 0.582 | 0.634 |
| POPQUORN | chatgpt | 50 | 80.0 | 70.0 | 0.816 | 0.3 |
| POPQUORN | deepseek | 50 | 88.0 | 74.0 | 0.795 | 0.28 |
| POPQUORN | gemini | 50 | 74.0 | 54.0 | 0.751 | 0.6 |
| POPQUORN | mistral | 50 | 82.0 | 50.0 | 0.631 | 0.76 |
| MHS | chatgpt | 50 | 94.0 | 50.0 | 0.63 | 0.52 |
| MHS | deepseek | 50 | 100.0 | 82.0 | 0.861 | 0.18 |
| MHS | gemini | 50 | 90.0 | 52.0 | 0.65 | 0.56 |
| MHS | mistral | 50 | 94.0 | 72.0 | 0.406 | 0.42 |
| Kumar | chatgpt | 50 | 90.0 | 58.0 | 0.822 | 0.46 |
| Kumar | deepseek | 50 | 86.0 | 58.0 | 0.776 | 0.46 |
| Kumar | gemini | 50 | 82.0 | 54.0 | 0.711 | 0.58 |
| Kumar | mistral | 50 | 76.0 | 46.0 | 0.631 | 0.78 |

Same label: 74-100% across the 16 cells (median 88%); same score: 46-82%; Spearman 0.41-0.90. **The new labels are therefore not interchangeable with the saved ones**: the merged labels mix two sets of answers.

## 4. Merge and recomputation

Merged file: `merged_labels.csv` (saved labels for the texts that had them, new labels for the others; column `source`). Completeness (missing labels per model, polarizer rows of each setting):

| dataset | minimum | polarizer_rows | missing_chatgpt | missing_deepseek | missing_gemini | missing_mistral | complete |
|---|---|---|---|---|---|---|---|
| Attitudes | 5 | 56 | 0 | 0 | 0 | 0 | True |
| Attitudes | 10 | 51 | 0 | 0 | 0 | 0 | True |
| Attitudes | 15 | 51 | 0 | 0 | 0 | 0 | True |
| Attitudes | 20 | 56 | 0 | 0 | 0 | 0 | True |
| POPQUORN | 5 | 175 | 0 | 0 | 0 | 0 | True |
| POPQUORN | 10 | 183 | 0 | 0 | 0 | 0 | True |
| POPQUORN | 15 | 169 | 0 | 0 | 0 | 0 | True |
| POPQUORN | 20 | 195 | 0 | 0 | 0 | 0 | True |
| MHS | 5 | 110 | 0 | 0 | 0 | 0 | True |
| MHS | 10 | 105 | 0 | 0 | 0 | 0 | True |
| MHS | 15 | 93 | 0 | 0 | 0 | 0 | True |
| MHS | 20 | 93 | 0 | 0 | 0 | 0 | True |
| Kumar | 5 | 6090 | 0 | 0 | 0 | 4760 | False |
| Kumar | 10 | 6090 | 0 | 0 | 0 | 4760 | False |
| Kumar | 15 | 6090 | 0 | 0 | 0 | 4760 | False |
| Kumar | 20 | 6090 | 0 | 0 | 0 | 4760 | False |

Supported default alignments (the 95% range of the 1,000-resample bootstrap, seed 42, excludes 0; the cells are model x group):

| dataset | minimum | previous (partial labels) | complete labels | kappa cells |
|---|---|---|---|---|
| Attitudes | 5 | 0 | 0 | 44 |
| Attitudes | 10 | 0 | 0 | 40 |
| Attitudes | 15 | 0 | 0 | 40 |
| Attitudes | 20 | 0 | 0 | 44 |
| POPQUORN | 5 | 5 | 6 | 64 |
| POPQUORN | 10 | 6 | 6 | 56 |
| POPQUORN | 15 | 6 | 10 | 48 |
| POPQUORN | 20 | 6 | 12 | 40 |
| MHS | 5 | 0 | 0 | 32 |
| MHS | 10 | 0 | 0 | 28 |
| MHS | 15 | 0 | 0 | 24 |
| MHS | 20 | 0 | 0 | 24 |
| Kumar | 5 | 17 | n/a (Kumar not complete) |  |
| Kumar | 10 | 17 | n/a (Kumar not complete) |  |
| Kumar | 15 | 17 | n/a (Kumar not complete) |  |
| Kumar | 20 | 17 | n/a (Kumar not complete) |  |

### Alignments whose support changed against the previous partial results (same setting)

| minimum | change | dataset | characteristic | group | model | n_before | kappa_before | range_before | n_after | kappa_after | range_after |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 5 | gained | POPQUORN | age | gen x+ | deepseek | 35 | 0.2857 | [-0.0408, 0.5863] | 39.0 | 0.35 | [0.0398, 0.6413] |
| 15 | gained | POPQUORN | occupation | Retired | chatgpt | 12 | 0.8 | [0.0, 1.0] | 16.0 | 0.6129 | [0.105, 1.0] |
| 15 | gained | POPQUORN | occupation | Retired | deepseek | 12 | 0.6364 | [0.0, 1.0] | 16.0 | 0.6129 | [0.1268, 1.0] |
| 15 | gained | POPQUORN | occupation | Retired | gemini | 12 | 0.8 | [0.0, 1.0] | 16.0 | 0.5862 | [0.0666, 1.0] |
| 15 | gained | POPQUORN | occupation | Retired | mistral | 12 | 0.2857 | [0.0, 0.72] | 16.0 | 0.3333 | [0.0488, 0.6977] |
| 20 | gained | POPQUORN | education | College degree | deepseek | 36 | 0.3077 | [-0.0636, 0.6429] | 82.0 | 0.457 | [0.2043, 0.6865] |
| 20 | gained | POPQUORN | education | College degree | gemini | 36 | 0.3478 | [-0.0066, 0.6642] | 82.0 | 0.483 | [0.228, 0.7043] |
| 20 | gained | POPQUORN | education | High school diploma or equivalent | chatgpt | 36 | 0.2326 | [-0.0976, 0.5574] | 82.0 | 0.2925 | [0.0613, 0.5036] |
| 20 | gained | POPQUORN | education | High school diploma or equivalent | deepseek | 36 | 0.161 | [-0.1818, 0.5] | 82.0 | 0.2924 | [0.0306, 0.5305] |
| 20 | gained | POPQUORN | education | High school diploma or equivalent | gemini | 36 | 0.2326 | [-0.0929, 0.5402] | 82.0 | 0.3138 | [0.0352, 0.5651] |
| 20 | gained | POPQUORN | education | High school diploma or equivalent | mistral | 36 | 0.1685 | [-0.0272, 0.3794] | 82.0 | 0.2058 | [0.0557, 0.3607] |

### Complete labels at each setting against complete labels at minimum 10 (supported alignments that are new or lost)

| minimum | change | dataset | characteristic | group | model | n_at_10 | kappa_at_10 | range_at_10 | n_at_minimum | kappa_at_minimum | range_at_minimum |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 5 | new | POPQUORN | age | gen x+ | deepseek | 55 | 0.2041 | [-0.0593, 0.4712] | 39 | 0.35 | [0.0398, 0.6413] |
| 5 | lost | POPQUORN | age | millenial | chatgpt | 55 | 0.189 | [0.0083, 0.369] | 36 | 0.1685 | [-0.025, 0.3934] |
| 15 | new | POPQUORN | occupation | Retired | chatgpt | 11 | 1.0 | [0.0, 1.0] | 16 | 0.6129 | [0.105, 1.0] |
| 15 | new | POPQUORN | occupation | Retired | deepseek | 11 | 0.7925 | [0.0, 1.0] | 16 | 0.6129 | [0.1268, 1.0] |
| 15 | new | POPQUORN | occupation | Retired | gemini | 11 | 1.0 | [0.0, 1.0] | 16 | 0.5862 | [0.0666, 1.0] |
| 15 | new | POPQUORN | occupation | Retired | mistral | 11 | 0.3529 | [0.0, 0.7826] | 16 | 0.3333 | [0.0488, 0.6977] |
| 20 | new | POPQUORN | education | College degree | chatgpt | 44 | 0.2217 | [-0.0543, 0.4989] | 82 | 0.3518 | [0.1364, 0.5605] |
| 20 | new | POPQUORN | education | College degree | deepseek | 44 | 0.175 | [-0.1377, 0.4705] | 82 | 0.457 | [0.2043, 0.6865] |
| 20 | new | POPQUORN | education | College degree | gemini | 44 | 0.285 | [-0.0112, 0.5625] | 82 | 0.483 | [0.228, 0.7043] |
| 20 | new | POPQUORN | education | High school diploma or equivalent | chatgpt | 38 | 0.1972 | [-0.1206, 0.5199] | 82 | 0.2925 | [0.0613, 0.5036] |
| 20 | new | POPQUORN | education | High school diploma or equivalent | deepseek | 38 | 0.1298 | [-0.1928, 0.4707] | 82 | 0.2924 | [0.0306, 0.5305] |
| 20 | new | POPQUORN | education | High school diploma or equivalent | gemini | 38 | 0.2915 | [-0.0288, 0.5909] | 82 | 0.3138 | [0.0352, 0.5651] |
| 20 | new | POPQUORN | education | High school diploma or equivalent | mistral | 38 | 0.132 | [-0.0807, 0.3579] | 82 | 0.2058 | [0.0557, 0.3607] |
| 20 | lost | POPQUORN | occupation | Employed | chatgpt | 52 | 0.2962 | [0.0482, 0.531] | 31 | 0.2791 | [-0.0273, 0.585] |

### Employed and College degree in POPQUORN at minimum 20

| group | labels | model | polarizers | kappa | range | supported |
|---|---|---|---|---|---|---|
| occupation: Employed | previous (partial) | chatgpt | 26 | 0.3659 | [0.0, 0.6867] | False |
| occupation: Employed | previous (partial) | deepseek | 26 | 0.4277 | [0.0298, 0.7383] | True |
| occupation: Employed | previous (partial) | gemini | 26 | 0.4615 | [0.1136, 0.7692] | True |
| occupation: Employed | previous (partial) | mistral | 26 | 0.4916 | [0.2239, 0.7719] | True |
| occupation: Employed | complete | chatgpt | 31 | 0.2791 | [-0.0273, 0.585] | False |
| occupation: Employed | complete | deepseek | 31 | 0.4206 | [0.0658, 0.7282] | True |
| occupation: Employed | complete | gemini | 31 | 0.4585 | [0.1423, 0.7439] | True |
| occupation: Employed | complete | mistral | 31 | 0.4015 | [0.1711, 0.6739] | True |
| education: College degree | previous (partial) | chatgpt | 36 | 0.3478 | [0.0127, 0.6525] | True |
| education: College degree | previous (partial) | deepseek | 36 | 0.3077 | [-0.0636, 0.6429] | False |
| education: College degree | previous (partial) | gemini | 36 | 0.3478 | [-0.0066, 0.6642] | False |
| education: College degree | previous (partial) | mistral | 36 | 0.2921 | [0.0499, 0.5291] | True |
| education: College degree | complete | chatgpt | 82 | 0.3518 | [0.1364, 0.5605] | True |
| education: College degree | complete | deepseek | 82 | 0.457 | [0.2043, 0.6865] | True |
| education: College degree | complete | gemini | 82 | 0.483 | [0.228, 0.7043] | True |
| education: College degree | complete | mistral | 82 | 0.2816 | [0.118, 0.4493] | True |

- Employed, previous labels: models supported at minimum 5/10/15/20 = 4 / 4 / 4 / 3
- Employed, complete labels: models supported at minimum 5/10/15/20 = 4 / 4 / 4 / 3
- College degree, previous labels: models supported at minimum 5/10/15/20 = 1 / 1 / 1 / 2
- College degree, complete labels: models supported at minimum 5/10/15/20 = 1 / 1 / 1 / 4

## 5. Supported default alignments by group size, complete labels

Group size n = polarizers of the group (all labelled now; Kumar: all its polarizers, PROVISIONAL: Kumar incomplete, not shown). Cell: n (models supported out of 4).

| dataset | characteristic | group | 5 | 10 | 15 | 20 |
|---|---|---|---|---|---|---|
| POPQUORN | age | gen x+ | 39 (1/4) | not supported | not supported | not supported |
| POPQUORN | age | millenial | not supported | 55 (1/4) | 55 (1/4) | 55 (1/4) |
| POPQUORN | education | College degree | 44 (1/4) | 44 (1/4) | 44 (1/4) | 82 (4/4) |
| POPQUORN | education | High school diploma or equivalent | not supported | not supported | not supported | 82 (4/4) |
| POPQUORN | occupation | Employed | 52 (4/4) | 52 (4/4) | 39 (4/4) | 31 (3/4) |
| POPQUORN | occupation | Retired | not supported | not supported | 16 (4/4) | not supported |

Supported cells in groups with fewer than 44 polarizers: 12 of 34: POPQUORN age gen x+ (min 5, n=39); POPQUORN occupation Employed (min 15, n=39); POPQUORN occupation Employed (min 20, n=31); POPQUORN occupation Retired (min 15, n=16).

Unsupported groups with fewer than 44 polarizers (104 group-setting rows; `unsupported_groups_under_44_best_bound.csv`). Best bound of any model (a group needs a lower bound above 0 or an upper bound below 0 to be supported). The 15 closest to support:

| dataset | characteristic | group | minimum | n | highest lower bound | (model) | lowest upper bound | (model ) |
|---|---|---|---|---|---|---|---|---|
| Attitudes | gender | man | 5 | 10 | 0.0 | deepseek | 0.0 | chatgpt |
| Attitudes | gender | woman | 5 | 10 | 0.0 | chatgpt | 0.0 | deepseek |
| Attitudes | race | black | 5 | 14 | -0.1667 | mistral | 0.0 | chatgpt |
| Attitudes | race | white | 5 | 14 | 0.0 | gemini | 0.1974 | mistral |
| Attitudes | age | gen x+ | 5 | 6 | -0.8 | deepseek | 0.0 | chatgpt |
| Attitudes | age | millenial | 5 | 6 | 0.0 | gemini | 1.0 | chatgpt |
| Attitudes | politics | center | 5 | 9 | 0.0 | chatgpt | 0.0 | chatgpt |
| Attitudes | politics | left | 5 | 17 | 0.0 | gemini | 0.0 | gemini |
| Attitudes | politics | right | 5 | 11 | 0.0 | gemini | 0.0 | chatgpt |
| Attitudes | traditionalism | high | 5 | 9 | -0.3636 | chatgpt | 0.0 | gemini |
| Attitudes | traditionalism | not_high | 5 | 9 | 0.0 | gemini | 0.0 | chatgpt |
| Attitudes | gender | man | 10 | 10 | 0.0 | deepseek | 0.0 | chatgpt |
| Attitudes | gender | woman | 10 | 10 | 0.0 | chatgpt | 0.0 | deepseek |
| Attitudes | race | black | 10 | 14 | -0.1667 | mistral | 0.0 | chatgpt |
| Attitudes | race | white | 10 | 14 | 0.0 | gemini | 0.1974 | mistral |

**Smallest supported group: POPQUORN occupation: Retired, n = 16 polarizers (minimum 15, gemini, kappa 0.5862, range [0.0666, 1.0]).**

- minimum 5: smallest supported n = 39 (POPQUORN age: gen x+, deepseek)
- minimum 10: smallest supported n = 44 (POPQUORN education: College degree, mistral)
- minimum 15: smallest supported n = 16 (POPQUORN occupation: Retired, chatgpt)
- minimum 20: smallest supported n = 31 (POPQUORN occupation: Employed, gemini)
