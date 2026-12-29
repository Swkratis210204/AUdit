"""Step 1: before anything is built, reproduce the paper's saved values for the four original models (difference 0) and check that the new models were
labeled on the same ids. Writes results/step1_*.csv and prints a summary. Saved labels only."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import numpy as np
import pandas as pd

from lib07 import *                                                                          # noqa: F401,F403
from lib07 import HERE, NEW, NEW_LABELS, OLD, OUT, RESULTS, SIX, kappa_all, load_make_tables
from polaudit.model_comparison import compare_models
from polaudit.persona_annotation import collect_persona_runs

OUT.mkdir(exist_ok=True)
KEY = ["dataset", "model", "characteristic", "group", "prompt"]
NUM = ["n_texts", "kappa", "ci_low", "ci_high", "se", "pct_toxic_model", "pct_toxic_group", "constant_model", "constant_group", "small_n", "resamples_without_value"]
ok = True


def report(name, passed, detail=""):
    global ok
    ok &= bool(passed)
    print(f"[{'OK' if passed else 'DIFFERENT'}] {name} {detail}")


by_group = kappa_all()
by_group.to_csv(OUT / "kappa_by_group_six_models_both_prompts.csv", index=False, encoding="utf-8")

# 1. the kappa tables of the four original models, both prompts, against the saved files
checks = []
for prompt, folder in (("baseline", "default"), ("scd", "scd")):
    paper = pd.read_csv(RESULTS / "kappa" / folder / "kappa_by_group.csv")
    mine = by_group[(by_group["prompt"] == prompt) & by_group["model"].isin(OLD)]
    merged = paper.merge(mine, on=KEY, how="outer", suffixes=("_paper", "_new"), indicator=True)
    both = merged[merged["_merge"] == "both"]
    worst = max(float(np.abs(both[f"{c}_paper"].astype(float) - both[f"{c}_new"].astype(float)).max()) for c in NUM)
    differing = int(sum(((both[f"{c}_paper"].astype(float) - both[f"{c}_new"].astype(float)).abs() > 0).sum() for c in NUM))
    report(f"kappa_by_group, {prompt} prompt, four original models", len(both) == len(paper) == len(mine) and worst == 0,
           f"cells paper={len(paper)} recomputed={len(mine)} matched={len(both)} largest difference over {len(NUM)} columns={worst} differing values={differing}")
    checks.append({"prompt": prompt, "cells_paper": len(paper), "cells_recomputed": len(mine), "cells_matched": len(both), "largest_difference": worst,
                   "differing_values": differing})
pd.DataFrame(checks).to_csv(OUT / "step1_kappa_reproduction.csv", index=False)

# 2. the two example cells of the brief, in the saved table and in the recomputed one, and as printed by the paper's own table code
default = by_group[by_group["prompt"] == "baseline"]
examples = [("popquorn", "occupation", "Employed", "chatgpt", "0.30", "0.12"), ("kumar", "race", "White", "chatgpt", "0.20", "0.08")]
mt = load_make_tables()
for dataset, characteristic, group, model, value, se in examples:
    row = default[(default.dataset == dataset) & (default.characteristic == characteristic) & (default.group == group) & (default.model == model)].iloc[0]
    printed = mt.cell(row, cutoff=False)
    report(f"{dataset} {group} {model} = {value} ({se}) supported", f"{row.kappa:.2f}" == value and f"{row.se:.2f}" == se and printed.startswith("\\aln{"),
           f"-> kappa={row.kappa} se={row.se} range=[{row.ci_low}, {row.ci_high}] printed as {printed}")

# 3. the figure: the four-model matrices against the saved files (and the values quoted in the brief)
saved_m, saved_p = pd.read_csv(RESULTS / "model_comparison" / "matrices.csv"), pd.read_csv(RESULTS / "model_comparison" / "pairwise.csv")
again = compare_models(RESULTS)
m_diff = float(np.abs(saved_m[OLD].to_numpy(float) - again["matrices"][OLD].to_numpy(float)).max())
p_diff = float(np.abs(saved_p[["n_texts", "spearman", "kappa", "agreement_pct"]].to_numpy(float) - again["pairwise"][["n_texts", "spearman", "kappa", "agreement_pct"]].to_numpy(float)).max())
report("model-agreement matrices and pairwise table, four original models", m_diff == 0 and p_diff == 0 and len(saved_m) == len(again["matrices"]),
       f"largest difference matrices={m_diff} pairwise={p_diff}")
quoted = {"spearman": {"attitudes": 0.78, "popquorn": 0.79, "mhs": 0.76, "kumar": 0.82}, "kappa": {"attitudes": 0.57, "popquorn": 0.65, "mhs": 0.43, "kumar": 0.71}}
for measure, values in quoted.items():
    for dataset, value in values.items():
        got = float(saved_p[(saved_p.dataset == dataset) & (saved_p.model_a == "chatgpt") & (saved_p.model_b == "deepseek")][measure].iloc[0])
        report(f"ChatGPT-DeepSeek {measure} {dataset} = {value}", round(got, 2) == value, f"-> {got}")

# 4. the same ids
for dataset in ["attitudes", "popquorn", "mhs", "kumar"]:
    ids = {m: pd.read_csv((RESULTS if m in OLD else NEW_LABELS) / dataset / "baseline" / f"{m}.csv", dtype={"item_id": str})["item_id"].tolist() for m in SIX}
    same_set = all(set(ids[m]) == set(ids["chatgpt"]) for m in SIX)
    same_order = all(ids[m] == ids["chatgpt"] for m in SIX)
    report(f"{dataset}: default-prompt text ids, six models", same_set and same_order, f"texts={len(ids['chatgpt'])} same set={same_set} same order={same_order}")
scd = {"old": collect_persona_runs(RESULTS, "scd"), "new": collect_persona_runs(NEW_LABELS, "scd")}
for dataset in ["attitudes", "popquorn", "mhs", "kumar"]:
    keys = {}
    for m in SIX:
        part = scd["old" if m in OLD else "new"]
        part = part[(part["dataset"] == dataset) & (part["model"] == m)]
        keys[m] = set(zip(part["dimension"], part["item_id"], part["group"]))
    report(f"{dataset}: persona-prompt (text, characteristic, group) ids, six models", all(keys[m] == keys["chatgpt"] for m in SIX), f"ratings={len(keys['chatgpt'])}")

print("\nSTEP 1:", "everything matches, difference 0" if ok else "SOMETHING DIFFERS: stop")
sys.exit(0 if ok else 1)
