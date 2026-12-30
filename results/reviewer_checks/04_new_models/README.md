# 04 Two newer models: labels, tables, figures, comparison

Two newer models, GPT-5.4 (`gpt-5.4-mini-2026-03-17`) and Gem-3.5 (`gemini-3.5-flash-lite`), were run with the paper's default prompt and its prompt invariance (persona) prompt
on the same texts as the four original models (41 / 154 / 95 / 340 texts for the default prompt; 51 / 183 / 105 / 342 text x characteristic rows for the persona prompt).
Only the labelling (folder root) used an API; everything in the subfolders reads saved labels only.

| where | what |
|---|---|
| `new_models_lib.py`, `pilot*.py`, `run_full.py` | the labelling: prompts copied unchanged from the paper, the two models' settings, the call log and resume logic |
| `labels/<dataset>/{baseline,scd}/<model>.csv` (+ `raw/`) | the new labels; `labels/*_calls.jsonl`, `labels/run_log.csv`, `labels/settings.json` |
| `pilot/` | the 20-row pilots run before the full run |
| `report.py`, `report/` | counts, parse failures and toxic shares (no API call) |
| `tables_and_figures/` | the paper's alignment tables (default, prompt invariance) and the six-model agreement figures for the new models; step 1 reproduces the four original models with difference 0. `results/` holds the tables, figures and the setup table. |
| `family_comparison/` | every supported alignment of the six models, and the comparison ChatGPT vs GPT-5.4 and Gemini vs Gem-3.5 (in both / only old / only new) |
| `newer_tables_tex/` | `newer_default.tex` and `newer_invariance.tex`: the tabulars for the two new models in the paper's layout, with the `\aln` / `\mis` macros |

Run from the repository root (labelling only once; it calls the APIs): `py new_results/reviewer_checks/04_new_models/run_full.py <gpt54mini|gemini35lite>`.
Then, with no API: `py -I .../tables_and_figures/step1_verify.py`, `build.py`, `pivot_pit.py`; `py -I .../family_comparison/family_comparison.py`; `py -I .../newer_tables_tex/build_newer.py`.
