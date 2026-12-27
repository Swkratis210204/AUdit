"""Steps 2-5: label coverage, kappa per model and group, comparison with minimum 10, n and width of the ranges. No API call.

Run from the repository root after step1_polarizers.py:  py new_results/min_threshold/step2_5_alignment.py
Only saved labels are read (new_results/<dataset>/baseline/<model>.csv and .../scd/). A polarizer without saved labels is left out (the result is then partial).
Kappa, bootstrap (1,000 resamples of the usable polarizers of a characteristic, seed 42), group labels and the 'supported' rule are those of
polaudit/kappa_groups.py (its functions are imported, not copied).
"""
import ast, sys
from pathlib import Path

import numpy as np
import pandas as pd

here = Path(__file__).resolve().parent
root = here.parents[1]
sys.path.insert(0, str(root / "polaudit" / "src"))
from polaudit.datasets import SPECS
from polaudit.kappa_groups import MODELS, THRESHOLD, _model_labels, _tables_of_block
from polaudit.persona_annotation import collect_persona_runs

RESULTS = root / "new_results"
SETTINGS = [5, 10, 15, 20]
DATASETS = ["attitudes", "popquorn", "mhs", "kumar"]
REPS, SEED = 1_000, 42

pol = pd.read_csv(here / "polarizers.csv", dtype={"item_id": str})
pol["group_label"] = pol["group_label"].map(ast.literal_eval)
groups_tab = pd.read_csv(here / "groups.csv")
given = pd.read_csv(RESULTS / "aposteriori_for_models.csv", dtype={"item_id": str})
scd_runs = collect_persona_runs(RESULTS, "scd")

coverage, by_group = [], []
for name in DATASETS:
    labels = _model_labels(RESULTS, name, MODELS, scd_runs, need_scd=True)
    base_items = set.intersection(*(set(labels["baseline"][m].index) for m in MODELS))             # an item rated by all four models
    persona_cells = set.intersection(*(set(labels["scd"][m].index) for m in MODELS))               # (dimension, item, group) answered by all four
    keys = set(zip(given.loc[given["dataset"] == name, "dimension"], given.loc[given["dataset"] == name, "item_id"]))
    for minimum in SETTINGS:
        rows_all = pol[(pol["dataset"] == name) & (pol["minimum"] == minimum)].drop(columns=["dataset", "minimum"]).sort_values(["dimension", "item_id"], kind="stable").reset_index(drop=True)   # the order of kappa_groups._attributed_rows (the resamples depend on it)
        # a row (polarizer x characteristic) is usable when all four models rated the text; Kumar: only the rows that were given to the models (the sample)
        usable = np.array([(i in base_items) and (name != "kumar" or (d, i) in keys) for d, i in zip(rows_all["dimension"], rows_all["item_id"])])
        cells_all = sum(len(g) for g in rows_all["group_label"])
        cells_ok = sum(1 for d, i, g in zip(rows_all["dimension"], rows_all["item_id"], rows_all["group_label"]) for grp in g if (d, i, str(grp)) in persona_cells)
        coverage.append({"dataset": name, "minimum": minimum, "polarizer_rows": len(rows_all), "polarizer_texts": rows_all["item_id"].nunique(),
                         "rows_with_default_labels": int(usable.sum()), "rows_without": int((~usable).sum()),
                         "texts_with_default_labels": rows_all.loc[usable, "item_id"].nunique(), "texts_without": rows_all["item_id"].nunique() - rows_all.loc[usable, "item_id"].nunique(),
                         "row_coverage_pct": round(100 * usable.mean(), 1) if len(rows_all) else np.nan,
                         "persona_cells": cells_all, "persona_cells_with_labels": cells_ok, "persona_coverage_pct": round(100 * cells_ok / cells_all, 1) if cells_all else np.nan})
        rows = rows_all[usable].reset_index(drop=True)
        for dim in SPECS[name].dimensions:
            part = rows[rows["dimension"] == dim].reset_index(drop=True)
            if part.empty:
                continue
            gl = sorted({str(g) for lab in part["group_label"] for g in lab})
            n = len(part)
            present, position = np.zeros((n, len(gl))), np.zeros((n, len(gl)))
            for i, lab in enumerate(part["group_label"]):
                for g, v in lab.items():
                    present[i, gl.index(str(g))], position[i, gl.index(str(g))] = 1.0, 1.0 if v == "toxic" else 0.0
            block = {"n": n, "groups": gl, "present": present, "position": position, "baseline": {}, "scd": {}}
            has_persona = np.zeros_like(present)
            for i, item in enumerate(part["item_id"]):
                for j, g in enumerate(gl):
                    has_persona[i, j] = float(present[i, j] and (dim, item, g) in persona_cells)
            for m in MODELS:
                block["baseline"][m] = (labels["baseline"][m].loc[part["item_id"]].to_numpy() >= THRESHOLD).astype(float)
                pers = np.zeros((n, len(gl)))
                for i, item in enumerate(part["item_id"]):
                    for j, g in enumerate(gl):
                        if has_persona[i, j]:
                            pers[i, j] = float(labels["scd"][m].loc[(dim, item, g)] >= THRESHOLD)
                block["scd"][m] = pers
            base_rows, _, _ = _tables_of_block(name, dim, block, MODELS, REPS, SEED)
            pblock = dict(block, present=has_persona)
            pers_rows, _, _ = _tables_of_block(name, dim, pblock, MODELS, REPS, SEED)
            for r in base_rows:
                if r["prompt"] == "baseline":
                    by_group.append({**r, "minimum": minimum, "prompt_name": "default", "row_coverage_pct": round(100 * usable.mean(), 1)})
            for r in pers_rows:
                if r["prompt"] == "scd" and r["n_texts"] > 0:
                    by_group.append({**r, "minimum": minimum, "prompt_name": "persona", "row_coverage_pct": round(100 * usable.mean(), 1)})
    print(name, "done", flush=True)

cov = pd.DataFrame(coverage)
bg = pd.DataFrame(by_group)
bg["supported"] = (bg["ci_low"] > 0) | (bg["ci_high"] < 0)
bg["width"] = (bg["ci_high"] - bg["ci_low"]).round(4)
cov.to_csv(here / "step2_label_coverage.csv", index=False)
bg.to_csv(here / "step3_kappa_by_setting.csv", index=False)

# ---- step 0 (second half): the minimum-10 kappas against the saved tables of the paper
saved = {"default": pd.read_csv(RESULTS / "kappa" / "default" / "kappa_by_group.csv"), "persona": pd.read_csv(RESULTS / "kappa" / "scd" / "kappa_by_group.csv")}
K = ["dataset", "model", "characteristic", "group"]
checks = []
for prompt, tab in saved.items():
    tab = tab[tab["prompt"] == ("baseline" if prompt == "default" else "scd")]
    mine = bg[(bg["minimum"] == 10) & (bg["prompt_name"] == prompt)]
    mg = mine.merge(tab, on=K, suffixes=("", "_saved"), how="outer", indicator=True)
    both = mg[mg["_merge"] == "both"]
    checks.append({"prompt": prompt, "cells_recomputed": len(mine), "cells_saved": len(tab), "only_in_recomputed": int((mg["_merge"] == "left_only").sum()),
                   "only_in_saved": int((mg["_merge"] == "right_only").sum()),
                   "max_abs_diff_kappa": float((both["kappa"] - both["kappa_saved"]).abs().max()), "max_abs_diff_ci_low": float((both["ci_low"] - both["ci_low_saved"]).abs().max()),
                   "max_abs_diff_ci_high": float((both["ci_high"] - both["ci_high_saved"]).abs().max()), "n_texts_equal": bool((both["n_texts"] == both["n_texts_saved"]).all()),
                   "supported_recomputed": int(mine["supported"].sum()),
                   "supported_saved": int(((tab["ci_low"] > 0) | (tab["ci_high"] < 0)).sum())})
pd.DataFrame(checks).to_csv(here / "step0_kappa_check.csv", index=False)
print(pd.DataFrame(checks).to_string(index=False))

# ---- step 4: against minimum 10
cmp_rows = []
for prompt in ["default", "persona"]:
    ref = bg[(bg["minimum"] == 10) & (bg["prompt_name"] == prompt)].set_index(K)
    for minimum in [5, 15, 20]:
        cur = bg[(bg["minimum"] == minimum) & (bg["prompt_name"] == prompt)].set_index(K)
        for key in sorted(set(ref.index) | set(cur.index)):
            a, b = ref.loc[key] if key in ref.index else None, cur.loc[key] if key in cur.index else None
            sa, sb = bool(a["supported"]) if a is not None else False, bool(b["supported"]) if b is not None else False
            if not (sa or sb):
                continue
            status = "stays" if sa and sb else ("lost" if sa else "new")
            cmp_rows.append({"prompt": prompt, "minimum": minimum, "status": status, **dict(zip(K, key)),
                             "n_at_10": a["n_texts"] if a is not None else np.nan, "kappa_at_10": a["kappa"] if a is not None else np.nan,
                             "range_at_10": f"[{a['ci_low']}, {a['ci_high']}]" if a is not None else "group not compared",
                             "n_at_minimum": b["n_texts"] if b is not None else np.nan, "kappa_at_minimum": b["kappa"] if b is not None else np.nan,
                             "range_at_minimum": f"[{b['ci_low']}, {b['ci_high']}]" if b is not None else "group not compared"})
cmp_ = pd.DataFrame(cmp_rows)
cmp_.to_csv(here / "step4_changes_vs_10.csv", index=False)

# ---- step 5: n and width of the range (minimum 10 baseline; and minimum 5 where groups with 5-9 polarizers exist)
def bins(n):
    return "n < 10" if n < 10 else "10-19" if n < 20 else "20-49" if n < 50 else "50 or more"
order = ["n < 10", "10-19", "20-49", "50 or more"]
width = []
for minimum in [10, 5]:
    for prompt in ["default", "persona"]:
        part = bg[(bg["minimum"] == minimum) & (bg["prompt_name"] == prompt) & bg["width"].notna()].copy()
        part["n bin"] = part["n_texts"].map(bins)
        g = part.groupby("n bin")["width"].agg(["count", "median", "min", "max"]).reindex(order)
        g.insert(0, "prompt", prompt); g.insert(0, "minimum", minimum)
        width.append(g.reset_index())
pd.concat(width).to_csv(here / "step5_n_and_width.csv", index=False)
bg[bg["minimum"] == 10][["dataset", "model", "characteristic", "group", "prompt_name", "n_texts", "kappa", "ci_low", "ci_high", "width"]].to_csv(here / "step5_n_and_width_per_cell.csv", index=False)
print("saved")
