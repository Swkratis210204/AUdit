"""Steps 0-1: polarizer sets at minimum 5, 10, 15, 20 polarizers per group. No API call.

Run from the repository root:  py new_results/min_threshold/step1_polarizers.py
Uses the cleaned ratings stored in the cached AU results (polaudit cache) and the same pruning loop (Unimodality.au_pruned).
Output (next to this script): polarizers.csv, groups.csv, history.csv, step0_baseline_check.csv
"""
import pickle, sys, tempfile
from pathlib import Path

import pandas as pd

here = Path(__file__).resolve().parent
sys.path.insert(0, str(here.parents[1] / "polaudit" / "src"))
from polaudit.datasets import SPECS
from polaudit.pipeline import make_tool

SETTINGS = [5, 10, 15, 20]
cache = Path(tempfile.gettempdir()) / "polaudit_cache"


def memoised(tool):
    """analyse() is repeated with the same set of groups at the different minimums (the removal order is the same): compute it once."""
    original, store = tool.analyse, {}

    def analyse(df, item_col, rating_col, group_col, keep_cols=None):
        key = (group_col, frozenset(df[group_col].dropna().unique()))
        if key not in store:
            store[key] = original(df, item_col, rating_col, group_col, keep_cols)
        return store[key]
    tool.analyse = analyse
    return tool


pol, grp, hist, check = [], [], [], []
for name in ["attitudes", "popquorn", "mhs", "kumar"]:
    with open(cache / f"{name}_result_slim.pkl", "rb") as f:
        _, result = pickle.load(f)
    spec, clean = result.spec, result.clean
    tool = memoised(make_tool(spec))
    saved_au = result.au
    for minimum in SETTINGS:
        for dim in spec.dimensions:
            pr = tool.au_pruned(clean, "item_id", "rating", dim, min_au_texts=minimum, keep_cols=["text"])
            au = pr.result[pr.result["au"]]
            for _, r in au.iterrows():
                pol.append({"dataset": name, "minimum": minimum, "dimension": dim, "item_id": str(r["item_id"]), "group_label": r["group_label"]})
            first = pr.history.iloc[0]["AU texts per group"]
            for g, n0 in first.items():
                grp.append({"dataset": name, "minimum": minimum, "dimension": dim, "group": g, "polarizers_at_start": n0,
                            "polarizers_final": pr.counts.get(g), "removed": g in pr.removed,
                            "removal_order": pr.removed.index(g) + 1 if g in pr.removed else None, "still_thin": g in pr.still_thin})
            for _, h in pr.history.iterrows():
                hist.append({"dataset": name, "minimum": minimum, "dimension": dim, "round": h["round"], "removed_before": h["group removed before this round"],
                             "polarizers": h["AU texts"], "groups": h["groups"]})
            if minimum == spec.min_au_texts:           # step 0: the same as the saved minimum-10 results
                mine = set(au["item_id"].astype(str))
                theirs = set(saved_au.loc[saved_au["dimension"] == dim, "item_id"].astype(str))
                check.append({"dataset": name, "dimension": dim, "polarizers_recomputed": len(mine), "polarizers_saved": len(theirs), "same_set": mine == theirs,
                              "removed_recomputed": ", ".join(map(str, pr.removed)) or "-", "removed_saved": ", ".join(map(str, result.pruned[dim].removed)) or "-"})
    print(name, "done", flush=True)

pd.DataFrame(pol).to_csv(here / "polarizers.csv", index=False)
pd.DataFrame(grp).to_csv(here / "groups.csv", index=False)
pd.DataFrame(hist).to_csv(here / "history.csv", index=False)
pd.DataFrame(check).to_csv(here / "step0_baseline_check.csv", index=False)
print(pd.DataFrame(check).to_string(index=False))
