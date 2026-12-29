# 07 New-model tables and figures

The paper's alignment tables and agreement figure, for the two new models (GPT-5.4 = gpt-5.4-mini-2026-03-17, Gem-3.5 = gemini-3.5-flash-lite).
Saved labels only: no API call, no network. Nothing existing was changed.

| file | content |
|---|---|
| `lib07.py` | shared code: builds the six-model kappa table with polaudit's own functions (1,000 resamples, seed 42, minimum 10 polarizers) |
| `step1_verify.py` | Step 1: reproduces the saved values of the four original models (difference 0) and checks the ids of the new labels |
| `build.py` | builds the tables and figures with `paper/scripts/make_tables.py` and `paper/model_comparison.py` |
| `results/table2_default_prompt_new_models.tex/.txt` | Table 2, default prompt (the layout of `kappa_default_pivot`) |
| `results/table3_prompt_invariance_new_models.tex/.txt` | Table 3, prompt invariance prompt (the layout of the appendix tables `kappa_pit_<dataset>`); one file per dataset in `table3_per_dataset/` |
| `results/model_agreement_default.png/.pdf` | six-model agreement figure, default prompt (`_large`: the same figure 1.5 times larger) |
| `results/model_agreement_invariance.png/.pdf` | the same for the prompt invariance prompt |
| `results/agreement_matrices_*.csv`, `agreement_pairwise_*.csv` | the numbers behind the figures |
| `results/kappa_by_group_six_models_both_prompts.csv` | every kappa, range, se and Toxic share, six models, both prompts |
| `results/step1_kappa_reproduction.csv` | the Step 1 comparison with the saved paper tables |
| `inputs/` | files staged for the paper's functions (copies of saved labels' scores, and the new-model rows of the kappa table) |

Run: `py -I step1_verify.py` then `py -I build.py`.

Choices: the invariance figure compares the models' persona ratings per (text, characteristic, group), so its n is the number of group ratings (102, 375, 210, 684).
The two-model default table needed only the column count (`lllrcc`) and the `\cmidrule` range (2-6) of the paper's function changed.
