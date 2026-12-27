"""Parts 3-5 of the labelling follow-up. Reads the new labels (new_labels/<model>/...), the saved labels (read only), the polarizer sets of step 1.
Writes only into complete_labels/: new_labels_timestamps.csv, drift_check.csv, merged_labels.csv, completeness.csv, kappa_complete.csv, changes_*.csv, tables, summary.md.
Persona (prompt invariance) results are out of scope. Run from the repository root:  py new_results/min_threshold/labels_step3_analysis.py"""
import ast, json, sys
from pathlib import Path
import numpy as np
import pandas as pd
from scipy.stats import spearmanr

here = Path(__file__).resolve().parent
root = here.parents[1]
OUT = here / "complete_labels"
sys.path.insert(0, str(root / "polaudit" / "src"))
from polaudit.datasets import SPECS
from polaudit.kappa_groups import MODELS, THRESHOLD, _tables_of_block

R = root / "new_results"
DATASETS = ["attitudes", "popquorn", "mhs", "kumar"]
SETTINGS = [5, 10, 15, 20]
NAMES = {"attitudes": "Attitudes", "popquorn": "POPQUORN", "mhs": "MHS", "kumar": "Kumar"}

# ---- new labels with the time of each call (the time_utc of the batch in the raw file)
new, times = [], []
for m in MODELS:
    for run in ["missing", "drift"]:
        for raw in sorted((here / "new_labels" / m).glob(f"*/{run}/raw/{m}.raw.jsonl")):
            dataset = raw.parents[2].name
            for line in raw.read_text(encoding="utf-8").splitlines():
                r = json.loads(line)
                if r["status"] != "ok":
                    continue
                for i, p in zip(r["item_ids"], r["parsed"]):
                    new.append({"run": run, "dataset": dataset, "model": m, "item_id": str(i), "score": p["score"], "label": p["label"], "batch": r["batch"], "attempts": r["attempts"], "time_utc": r["time_utc"]})
new = pd.DataFrame(new)
new.to_csv(OUT / "new_labels_timestamps.csv", index=False)
old = {(d, m): pd.read_csv(R / d / "baseline" / f"{m}.csv", dtype={"item_id": str}).drop_duplicates("item_id").set_index("item_id") for d in DATASETS for m in MODELS}

# ---- part 3: drift
drift = []
for d in DATASETS:
    for m in MODELS:
        x = new[(new.run == "drift") & (new.dataset == d) & (new.model == m)].set_index("item_id")
        both = x.index.intersection(old[(d, m)].index)
        a, b = old[(d, m)].loc[both, "score"].astype(int), x.loc[both, "score"].astype(int)
        la, lb = old[(d, m)].loc[both, "label"], x.loc[both, "label"]
        rho = spearmanr(a, b).statistic if len(both) > 2 and a.nunique() > 1 and b.nunique() > 1 else np.nan
        drift.append({"dataset": d, "model": m, "texts": len(both), "identical_label_pct": round(100 * float((la == lb).mean()), 1), "identical_score_pct": round(100 * float((a == b).mean()), 1),
                      "spearman_score": round(float(rho), 3) if rho == rho else np.nan, "mean_abs_score_diff": round(float((a - b).abs().mean()), 3)})
drift = pd.DataFrame(drift)
drift.to_csv(OUT / "drift_check.csv", index=False)

# ---- part 4: merge (the saved labels are only read)
merged = []
for d in DATASETS:
    for m in MODELS:
        o = old[(d, m)].reset_index()[["item_id", "score", "label"]].assign(source="saved")
        n = new[(new.run == "missing") & (new.dataset == d) & (new.model == m)][["item_id", "score", "label"]].drop_duplicates("item_id").assign(source="new")
        n = n[~n.item_id.isin(o.item_id)]
        merged.append(pd.concat([o, n]).assign(dataset=d, model=m))
merged = pd.concat(merged, ignore_index=True)
merged.to_csv(OUT / "merged_labels.csv", index=False)
have = {(d, m): set(merged[(merged.dataset == d) & (merged.model == m)].item_id) for d in DATASETS for m in MODELS}

pol = pd.read_csv(here / "polarizers.csv", dtype={"item_id": str})
pol["group_label"] = pol["group_label"].map(ast.literal_eval)
comp = []
for d in DATASETS:
    for s in SETTINGS:
        part = pol[(pol.dataset == d) & (pol.minimum == s)]
        row = {"dataset": d, "minimum": s, "polarizer_rows": len(part)}
        for m in MODELS:
            row[f"missing_{m}"] = int((~part.item_id.isin(have[(d, m)])).sum())
        row["complete"] = all(row[f"missing_{m}"] == 0 for m in MODELS)
        comp.append(row)
comp = pd.DataFrame(comp)
comp.to_csv(OUT / "completeness.csv", index=False)

score = {(d, m): merged[(merged.dataset == d) & (merged.model == m)].drop_duplicates("item_id").set_index("item_id")["score"] for d in DATASETS for m in MODELS}
given = pd.read_csv(R / "aposteriori_for_models.csv", dtype={"item_id": str})
rows = []
for d in DATASETS:
    for s in SETTINGS:
        allrows = pol[(pol.dataset == d) & (pol.minimum == s)].drop(columns=["dataset", "minimum"]).sort_values(["dimension", "item_id"], kind="stable").reset_index(drop=True)
        done_ok = bool(comp[(comp.dataset == d) & (comp.minimum == s)].complete.iloc[0])
        variants = [("complete", allrows)] if done_ok else []                   # a setting with polarizers still unlabelled has no complete variant
        if d == "kumar":                                  # the 342-row sample of the paper, for reference
            keys = set(zip(given[given.dataset == d].dimension, given[given.dataset == d].item_id))
            variants.append(("sample_of_paper", allrows[[(a, b) in keys for a, b in zip(allrows.dimension, allrows.item_id)]].reset_index(drop=True)))
        for variant, rws in variants:
            for dim in SPECS[d].dimensions:
                part = rws[rws.dimension == dim].reset_index(drop=True)
                if part.empty:
                    continue
                gl = sorted({str(g) for lab in part.group_label for g in lab})
                n = len(part)
                present, position = np.zeros((n, len(gl))), np.zeros((n, len(gl)))
                for i, lab in enumerate(part.group_label):
                    for g, v in lab.items():
                        present[i, gl.index(str(g))], position[i, gl.index(str(g))] = 1.0, 1.0 if v == "toxic" else 0.0
                block = {"n": n, "groups": gl, "present": present, "position": position, "scd": {m: np.zeros((n, len(gl))) for m in MODELS},
                         "baseline": {m: (score[(d, m)].loc[part.item_id].to_numpy() >= THRESHOLD).astype(float) for m in MODELS}}
                for r in _tables_of_block(d, dim, block, MODELS, 1000, 42)[0]:
                    if r["prompt"] == "baseline":
                        rows.append({**r, "minimum": s, "variant": variant})
kc = pd.DataFrame(rows)
kc["supported"] = (kc.ci_low > 0) | (kc.ci_high < 0)
kc["width"] = (kc.ci_high - kc.ci_low).round(4)
kc.to_csv(OUT / "kappa_complete.csv", index=False)

prev = pd.read_csv(here / "step3_kappa_by_setting.csv")
prev = prev[prev.prompt_name == "default"].copy(); prev["supported"] = (prev.ci_low > 0) | (prev.ci_high < 0)
K = ["dataset", "characteristic", "group", "model"]
comp_main = kc[kc.variant == "complete"]
chg = []
for s in SETTINGS:
    a = prev[prev.minimum == s].set_index(K); b = comp_main[comp_main.minimum == s].set_index(K)
    for key in sorted(set(a.index) | set(b.index)):
        pa, pb = a.loc[key] if key in a.index else None, b.loc[key] if key in b.index else None
        sa, sb = bool(pa["supported"]) if pa is not None else False, bool(pb["supported"]) if pb is not None else False
        if sa != sb:
            chg.append({"minimum": s, "change": "gained" if sb else "lost", **dict(zip(K, key)),
                        "n_before": pa["n_texts"] if pa is not None else np.nan, "kappa_before": pa["kappa"] if pa is not None else np.nan, "range_before": f"[{pa['ci_low']}, {pa['ci_high']}]" if pa is not None else "-",
                        "n_after": pb["n_texts"] if pb is not None else np.nan, "kappa_after": pb["kappa"] if pb is not None else np.nan, "range_after": f"[{pb['ci_low']}, {pb['ci_high']}]" if pb is not None else "-"})
chg = pd.DataFrame(chg)
chg.to_csv(OUT / "changes_vs_previous_partial.csv", index=False)
# complete results at the setting against complete results at 10
chg10 = []
ref = comp_main[comp_main.minimum == 10].set_index(K)
for s in [5, 15, 20]:
    b = comp_main[comp_main.minimum == s].set_index(K)
    for key in sorted(set(ref.index) | set(b.index)):
        pa, pb = ref.loc[key] if key in ref.index else None, b.loc[key] if key in b.index else None
        sa, sb = bool(pa["supported"]) if pa is not None else False, bool(pb["supported"]) if pb is not None else False
        if sa != sb:
            chg10.append({"minimum": s, "change": "new" if sb else "lost", **dict(zip(K, key)), "n_at_10": pa["n_texts"] if pa is not None else np.nan, "kappa_at_10": pa["kappa"] if pa is not None else np.nan,
                          "range_at_10": f"[{pa['ci_low']}, {pa['ci_high']}]" if pa is not None else "-", "n_at_minimum": pb["n_texts"] if pb is not None else np.nan,
                          "kappa_at_minimum": pb["kappa"] if pb is not None else np.nan, "range_at_minimum": f"[{pb['ci_low']}, {pb['ci_high']}]" if pb is not None else "-"})
pd.DataFrame(chg10).to_csv(OUT / "changes_vs_complete_10.csv", index=False)
print("done", len(kc), len(chg), len(chg10))
