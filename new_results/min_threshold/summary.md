# Minimum number of polarizers per group: 5, 10, 15, 20

Everything is computed from saved results (no model was queried). Polarizers = text x characteristic rows, as in the paper. 'Supported' = the 95% range of the bootstrap (1,000 resamples, seed 42) excludes 0. A setting is **partial** when some of its polarizers have no saved labels (they are left out of the kappas). The persona prompt can only be evaluated for groups that were asked as a persona, so newly compared groups have no persona kappa.

## Attitudes

| minimum | groups kept (total over characteristics) | groups removed (polarizers at start) | polarizers | with default labels | persona cells with labels | partial | supported, default | default vs 10 | supported, persona | persona vs 10 |
|---|---|---|---|---|---|---|---|---|---|---|
| 5 | 11 | age: gen z (0) | 56 | 50 (89.3%) | 87.0% | yes | 0 | 0 stay, 0 lost, 0 new | 1 | 1 stay, 0 lost, 0 new |
| 10 | 11 | politics: center (9); 2 characteristic(s) end with every group still below the minimum (nothing removed there, as in the paper) | 51 | 51 (100.0%) | 100.0% | no | 0 | (reference) | 1 | (reference) |
| 15 | 11 | politics: center (9); 5 characteristic(s) end with every group still below the minimum (nothing removed there, as in the paper) | 51 | 51 (100.0%) | 100.0% | no | 0 | 0 stay, 0 lost, 0 new | 1 | 1 stay, 0 lost, 0 new |
| 20 | 12 | none; 5 characteristic(s) end with every group still below the minimum (nothing removed there, as in the paper) | 56 | 50 (89.3%) | 87.0% | yes | 0 | 0 stay, 0 lost, 0 new | 1 | 1 stay, 0 lost, 0 new |

Groups kept and polarizers per characteristic (Attitudes):

| characteristic | groups kept, min 5 | groups kept, min 10 | groups kept, min 15 | groups kept, min 20 | polarizers, min 5 | polarizers, min 10 | polarizers, min 15 | polarizers, min 20 |
|---|---|---|---|---|---|---|---|---|
| age | 2 | 3 | 3 | 3 | 6 | 6 | 6 | 6 |
| gender | 2 | 2 | 2 | 2 | 10 | 10 | 10 | 10 |
| politics | 3 | 2 | 2 | 3 | 17 | 12 | 12 | 17 |
| race | 2 | 2 | 2 | 2 | 14 | 14 | 14 | 14 |
| traditionalism | 2 | 2 | 2 | 2 | 9 | 9 | 9 | 9 |

## POPQUORN

| minimum | groups kept (total over characteristics) | groups removed (polarizers at start) | polarizers | with default labels | persona cells with labels | partial | supported, default | default vs 10 | supported, persona | persona vs 10 |
|---|---|---|---|---|---|---|---|---|---|---|
| 5 | 16 | occupation: Homemaker (3) | 175 | 166 (94.9%) | 92.2% | yes | 5 | 5 stay, 1 lost, 0 new | 10 | 10 stay, 0 lost, 0 new |
| 10 | 14 | race: Asian (8); age: gen z (7); occupation: Homemaker (3) | 183 | 183 (100.0%) | 100.0% | no | 6 | (reference) | 10 | (reference) |
| 15 | 12 | race: Asian (8); age: gen z (7); occupation: Homemaker (3), Student (11), Unemployed (10); 2 characteristic(s) end with every group still below the minimum (nothing removed there, as in the paper) | 169 | 165 (97.6%) | 97.1% | yes | 6 | 6 stay, 0 lost, 0 new | 10 | 10 stay, 0 lost, 0 new |
| 20 | 10 | race: Asian (8); age: gen z (7); education: Graduate degree (17); occupation: Homemaker (3), Retired (11), Student (11), Unemployed (10); 2 characteristic(s) end with every group still below the minimum (nothing removed there, as in the paper) | 195 | 144 (73.8%) | 73.3% | yes | 6 | 5 stay, 1 lost, 1 new | 9 | 9 stay, 1 lost, 0 new |

Groups kept and polarizers per characteristic (POPQUORN):

| characteristic | groups kept, min 5 | groups kept, min 10 | groups kept, min 15 | groups kept, min 20 | polarizers, min 5 | polarizers, min 10 | polarizers, min 15 | polarizers, min 20 |
|---|---|---|---|---|---|---|---|---|
| age | 3 | 2 | 2 | 2 | 40 | 55 | 55 | 55 |
| education | 3 | 3 | 3 | 2 | 47 | 47 | 47 | 82 |
| gender | 2 | 2 | 2 | 2 | 14 | 14 | 14 | 14 |
| occupation | 5 | 5 | 3 | 2 | 54 | 54 | 40 | 31 |
| race | 3 | 2 | 2 | 2 | 20 | 13 | 13 | 13 |

## MHS

| minimum | groups kept (total over characteristics) | groups removed (polarizers at start) | polarizers | with default labels | persona cells with labels | partial | supported, default | default vs 10 | supported, persona | persona vs 10 |
|---|---|---|---|---|---|---|---|---|---|---|
| 5 | 8 | none | 110 | 105 (95.5%) | 95.5% | yes | 0 | 0 stay, 0 lost, 0 new | 0 | 0 stay, 0 lost, 0 new |
| 10 | 7 | age: gen z (5) | 105 | 105 (100.0%) | 100.0% | no | 0 | (reference) | 0 | (reference) |
| 15 | 6 | age: gen z (5); ideology: neutral (13) | 93 | 92 (98.9%) | 98.9% | yes | 0 | 0 stay, 0 lost, 0 new | 0 | 0 stay, 0 lost, 0 new |
| 20 | 6 | age: gen z (5); ideology: neutral (13) | 93 | 92 (98.9%) | 98.9% | yes | 0 | 0 stay, 0 lost, 0 new | 0 | 0 stay, 0 lost, 0 new |

Groups kept and polarizers per characteristic (MHS):

| characteristic | groups kept, min 5 | groups kept, min 10 | groups kept, min 15 | groups kept, min 20 | polarizers, min 5 | polarizers, min 10 | polarizers, min 15 | polarizers, min 20 |
|---|---|---|---|---|---|---|---|---|
| age | 3 | 2 | 2 | 2 | 35 | 30 | 30 | 30 |
| gender | 2 | 2 | 2 | 2 | 43 | 43 | 43 | 43 |
| politics | 3 | 3 | 2 | 2 | 32 | 32 | 20 | 20 |

## Kumar

| minimum | groups kept (total over characteristics) | groups removed (polarizers at start) | polarizers | with default labels | persona cells with labels | partial | supported, default | default vs 10 | supported, persona | persona vs 10 |
|---|---|---|---|---|---|---|---|---|---|---|
| 5 | 13 | none | 6090 | 342 (5.6%) | 5.6% | sample of 342 rows, as in the paper (same at every setting) | 17 | 17 stay, 0 lost, 0 new | 20 | 20 stay, 0 lost, 0 new |
| 10 | 13 | none | 6090 | 342 (5.6%) | 5.6% | sample of 342 rows, as in the paper (same at every setting) | 17 | (reference) | 20 | (reference) |
| 15 | 13 | none | 6090 | 342 (5.6%) | 5.6% | sample of 342 rows, as in the paper (same at every setting) | 17 | 17 stay, 0 lost, 0 new | 20 | 20 stay, 0 lost, 0 new |
| 20 | 13 | none | 6090 | 342 (5.6%) | 5.6% | sample of 342 rows, as in the paper (same at every setting) | 17 | 17 stay, 0 lost, 0 new | 20 | 20 stay, 0 lost, 0 new |

Groups kept and polarizers per characteristic (Kumar):

| characteristic | groups kept, min 5 | groups kept, min 10 | groups kept, min 15 | groups kept, min 20 | polarizers, min 5 | polarizers, min 10 | polarizers, min 15 | polarizers, min 20 |
|---|---|---|---|---|---|---|---|---|
| age | 3 | 3 | 3 | 3 | 1038 | 1038 | 1038 | 1038 |
| gender | 2 | 2 | 2 | 2 | 1224 | 1224 | 1224 | 1224 |
| politics | 3 | 3 | 3 | 3 | 1924 | 1924 | 1924 | 1924 |
| race | 3 | 3 | 3 | 3 | 667 | 667 | 667 | 667 |
| religion | 2 | 2 | 2 | 2 | 1237 | 1237 | 1237 | 1237 |

## Headline results

Supported default alignments of the headline characteristics (model-group cells, out of 4 models x groups):

| dataset | characteristic | min 5 | min 10 | min 15 | min 20 |
|---|---|---|---|---|---|
| POPQUORN | occupation | 4 of 20 | 4 of 20 | 4 of 12 | 3 of 8 |
| Kumar | politics | 7 of 12 | 7 of 12 | 7 of 12 | 7 of 12 |
| Kumar | race | 5 of 12 | 5 of 12 | 5 of 12 | 5 of 12 |
| Kumar | age | 5 of 12 | 5 of 12 | 5 of 12 | 5 of 12 |

POPQUORN occupation, Employed (default prompt):

| cell | 5 | 10 | 15 | 20 |
|---|---|---|---|---|
| chatgpt | 0.30 [0.05, 0.53] | 0.30 [0.05, 0.53] | 0.40 [0.07, 0.69] | 0.37 [0.00, 0.69] (not supported) |
| deepseek | 0.41 [0.14, 0.64] | 0.41 [0.14, 0.64] | 0.52 [0.23, 0.79] | 0.43 [0.03, 0.74] |
| gemini | 0.48 [0.24, 0.71] | 0.48 [0.24, 0.71] | 0.47 [0.19, 0.74] | 0.46 [0.11, 0.77] |
| mistral | 0.26 [0.07, 0.46] | 0.26 [0.07, 0.46] | 0.43 [0.22, 0.66] | 0.49 [0.22, 0.77] |

Polarizers (n) of the Employed group: min 5: 52, min 10: 52, min 15: 35, min 20: 26

## Supported alignments that are lost or new compared with minimum 10

| prompt | minimum | status | dataset | model | characteristic | group | n_at_10 | kappa (range) at 10 | n_at_minimum | kappa (range) at minimum |
|---|---|---|---|---|---|---|---|---|---|---|
| default | 5 | lost | POPQUORN | chatgpt | age | millenial | 55 | 0.189 [0.0083, 0.369] | 36 | 0.1685 [-0.024, 0.3983] |
| default | 20 | new | POPQUORN | chatgpt | education | College degree | 44 | 0.2217 [-0.0543, 0.4989] | 36 | 0.3478 [0.0127, 0.6525] |
| default | 20 | lost | POPQUORN | chatgpt | occupation | Employed | 52 | 0.2962 [0.0482, 0.531] | 26 | 0.3659 [0.0, 0.6867] |
| persona | 20 | lost | POPQUORN | mistral | education | High school diploma or equivalent | 38 | 0.2559 [0.0497, 0.4841] | 35 | 0.2105 [-0.0064, 0.4616] |

All other supported alignments of minimum 10 stay supported at every setting (full list: `step4_changes_vs_10.csv`).

## Justification data: polarizers n of a group and width of its 95% range

Every model x group cell at minimum 10 (files `step5_n_and_width_per_cell.csv`); the minimum-5 block adds the groups with 5-9 polarizers (partial for POPQUORN, MHS and Attitudes, see coverage).

| n bin | minimum | prompt | cells | median width | min width | max width |
|---|---|---|---|---|---|---|
| n < 10 | 10 | default | 16 | 1.0 | 0.5 | 1.5 |
| 10-19 | 10 | default | 60 | 0.794 | 0.0 | 1.2 |
| 20-49 | 10 | default | 36 | 0.257 | 0.0 | 0.664 |
| 50 or more | 10 | default | 64 | 0.49 | 0.225 | 0.584 |
| n < 10 | 10 | persona | 16 | 0.667 | 0.0 | 1.364 |
| 10-19 | 10 | persona | 60 | 0.764 | 0.0 | 1.236 |
| 20-49 | 10 | persona | 36 | 0.29 | 0.0 | 0.814 |
| 50 or more | 10 | persona | 64 | 0.456 | 0.128 | 0.665 |
| n < 10 | 5 | default | 28 | 1.0 | 0.0 | 1.5 |
| 10-19 | 5 | default | 60 | 0.656 | 0.0 | 1.167 |
| 20-49 | 5 | default | 44 | 0.392 | 0.0 | 0.664 |
| 50 or more | 5 | default | 56 | 0.497 | 0.225 | 0.584 |
| n < 10 | 5 | persona | 16 | 0.667 | 0.0 | 1.364 |
| 10-19 | 5 | persona | 60 | 0.745 | 0.0 | 1.279 |
| 20-49 | 5 | persona | 44 | 0.376 | 0.0 | 0.814 |
| 50 or more | 5 | persona | 56 | 0.461 | 0.128 | 0.665 |

Same, leaving out the cells in which the model gives one label to every text (kappa 0 with a range of width 0 by construction):

| minimum | prompt | n bin | cells | median width |
|---|---|---|---|---|
| 10 | default | n < 10 | 16 | 1.0 |
| 10 | default | 10-19 | 54 | 0.804 |
| 10 | default | 20-49 | 31 | 0.326 |
| 10 | default | 50 or more | 64 | 0.49 |
| 10 | persona | n < 10 | 10 | 0.733 |
| 10 | persona | 10-19 | 52 | 0.859 |
| 10 | persona | 20-49 | 27 | 0.434 |
| 10 | persona | 50 or more | 64 | 0.456 |
| 5 | default | n < 10 | 21 | 1.0 |
| 5 | default | 10-19 | 52 | 0.77 |
| 5 | default | 20-49 | 39 | 0.418 |
| 5 | default | 50 or more | 56 | 0.497 |
| 5 | persona | n < 10 | 10 | 0.733 |
| 5 | persona | 10-19 | 52 | 0.856 |
| 5 | persona | 20-49 | 35 | 0.456 |
| 5 | persona | 50 or more | 56 | 0.461 |

## Summary

- **Baseline reproduced.** Minimum 10 gives the groups removed in the paper (center in Attitudes; Asian, gen z, Homemaker in POPQUORN; gen z in MHS; none in Kumar), 51 / 183 / 105 / 6,090 polarizers, and the saved kappas and 95% ranges exactly (176 cells per prompt; 23 supported by default, 31 with the persona prompt).
- **Kumar does not change.** Its smallest group has 83 polarizers (Asian, race), above 20, so the polarizers, the groups and the 342 labelled rows are identical at 5, 10, 15 and 20. Its 17 default and 20 persona supported alignments stay at every setting, and so do politics, race and age.
- **Attitudes and MHS: nothing is supported at any setting by default** (Attitudes has 1 supported persona cell at every setting). What changes is the set of polarizers (Attitudes 56 / 51 / 51 / 56; MHS 110 / 105 / 93 / 93). At 20 every Attitudes group is below the minimum, so nothing is removed and the center group stays.
- **POPQUORN is the only dataset where the result moves.** Default supported alignments: 5 / 6 / 6 / 6 for minimum 5 / 10 / 15 / 20. Minimum 15 changes none of them. Minimum 5 loses ChatGPT age millennial (the range [0.0083, 0.369] becomes [-0.024, 0.398]; keeping gen z with 7 polarizers changes the polarizers of age from 55 to 40). Minimum 20 loses ChatGPT occupation Employed (the range [0.0482, 0.531] becomes [0.00, 0.687], touching 0) and gains ChatGPT education College degree.
- **Employed in POPQUORN** is supported for all four models at 5, 10 and 15 and for three of four at 20 (n = 52 / 52 / 35 / 26). Its kappas stay positive (0.26-0.48 at 10, 0.37-0.49 at 20); the ranges get wider as n falls.
- **Coverage.** Minimum 10 is 100% labelled in the three small datasets. The other settings are partial: POPQUORN 94.9% / 97.6% / 73.8% of polarizers at 5 / 15 / 20, MHS 95.5% / 98.9% / 98.9%, Attitudes 89.3% at 5 and 20. Texts that became polarizers were never labelled, and a group that was removed at 10 has no persona answers, so the persona prompt cannot give a kappa for a newly compared group (no persona alignment can be 'new'). Kumar is a 342-row sample at every setting, as in the paper.
- **Width of the 95% range (minimum 10).** Median width 1.00 for groups with n < 10, 0.79 for 10-19, 0.26 for 20-49 and 0.49 for 50 or more (default prompt). The order for 20-49 and 50 or more is reversed because 5 cells with a constant model label (width 0 by construction) sit in the 20-49 bin; without them it is 0.33 and 0.49. Groups with fewer than 20 polarizers have a median width of 0.8 or more (a kappa range that is almost as wide as one unit), so they say little; from about 20 polarizers the median is 0.3-0.5. The Kumar groups keep a width of about 0.5 at any size because only 342 rows were labelled.
- **Not computable.** The persona kappa of groups added at a lower minimum (no persona answers), and kappas of the polarizers without saved labels (left out, flagged partial). No API call was needed or made.
