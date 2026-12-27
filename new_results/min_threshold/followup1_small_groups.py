"""Follow-up: (1) every supported default alignment with the polarizers of its group, and the best bound of the groups with fewer than 44 polarizers;
(2) the polarizers without saved labels (POPQUORN at 20, Attitudes at 5 and 20). Reads the csv files of the earlier steps; no API call.
Output: followup1_supported_default.csv, followup1_small_groups_best_bound.csv, followup2_unlabelled_polarizers.csv, followup_summary.md"""
import ast, sys
from pathlib import Path
import pandas as pd

here = Path(__file__).resolve().parent
root = here.parents[1]
sys.path.insert(0, str(root / "polaudit" / "src"))
from polaudit.kappa_groups import MODELS, _model_labels
from polaudit.persona_annotation import collect_persona_runs

bg = pd.read_csv(here / "step3_kappa_by_setting.csv")
grp = pd.read_csv(here / "groups.csv")
d = bg[bg.prompt_name == "default"].copy()
K = ["dataset", "characteristic", "group", "minimum"]
# total polarizers of the group (all of them, labelled or not) from the pruning step; n_texts = those with saved labels (used for the kappa)
g = grp.rename(columns={"dimension": "characteristic", "polarizers_final": "polarizers_of_group_total"})[["dataset", "minimum", "characteristic", "group", "polarizers_of_group_total"]]
g["characteristic"] = g["characteristic"]
d = d.merge(g, on=["dataset", "minimum", "characteristic", "group"], how="left")

sup = d[d.supported].copy()
sup["polarizers_with_labels"] = sup.n_texts
sup["range"] = "[" + sup.ci_low.astype(str) + ", " + sup.ci_high.astype(str) + "]"
sup = sup.sort_values(["dataset", "minimum", "characteristic", "group", "model"])
sup[["dataset", "minimum", "characteristic", "group", "model", "polarizers_of_group_total", "polarizers_with_labels", "kappa", "range"]].to_csv(here / "followup1_supported_default.csv", index=False)

small = d[d.n_texts < 44]
rows = []
for k, part in small.groupby(K, sort=False):
    pos, neg = part.loc[part.ci_low.idxmax()], part.loc[part.ci_high.idxmin()]
    rows.append({"dataset": k[0], "characteristic": k[1], "group": k[2], "minimum": k[3], "polarizers_with_labels": int(part.n_texts.iloc[0]),
                 "polarizers_of_group_total": part.polarizers_of_group_total.iloc[0],
                 "highest_lower_bound": pos.ci_low, "model_of_it": pos.model, "kappa_of_it": pos.kappa,
                 "lowest_upper_bound": neg.ci_high, "model_of_that": neg.model,
                 "any_model_supported": bool(part.supported.any()), "models_with_constant_label": int(part.constant_model.sum())})
sm = pd.DataFrame(rows)
sm.to_csv(here / "followup1_small_groups_best_bound.csv", index=False)

# ---- part 2: polarizers without saved labels
pol = pd.read_csv(here / "polarizers.csv", dtype={"item_id": str})
out, counts = [], []
for name, m in [("popquorn", 20), ("attitudes", 5), ("attitudes", 20)]:
    scd = collect_persona_runs(RESULTS := root / "new_results", "scd")
    labels = _model_labels(RESULTS, name, MODELS, scd, need_scd=True)
    base_items = set.intersection(*(set(labels["baseline"][mm].index) for mm in MODELS))
    persona = set.intersection(*(set(labels["scd"][mm].index) for mm in MODELS))
    part = pol[(pol.dataset == name) & (pol.minimum == m)].copy()
    part["group_label"] = part.group_label.map(ast.literal_eval)
    part["has_default_labels"] = part.item_id.isin(base_items)
    part["persona_cells_total"] = part.group_label.map(len)
    part["persona_cells_missing"] = [sum((dim, i, str(gg)) not in persona for gg in lab) for dim, i, lab in zip(part.dimension, part.item_id, part.group_label)]
    miss = part[~part.has_default_labels]
    for r in miss.itertuples():
        out.append({"dataset": name, "minimum": m, "dimension": r.dimension, "item_id": r.item_id, "groups_compared": ", ".join(r.group_label), "also_polarizer_at_10": bool(((pol.dataset == name) & (pol.minimum == 10) & (pol.dimension == r.dimension) & (pol.item_id == r.item_id)).any())})
    counts.append({"dataset": name, "minimum": m, "polarizer_rows": len(part), "rows_without_default_labels": len(miss), "distinct_texts_without": miss.item_id.nunique(),
                   "texts_without_but_labelled_via_other_characteristic": 0,
                   "rows_with_persona_cells_missing": int((part.persona_cells_missing > 0).sum()), "persona_cells_missing": int(part.persona_cells_missing.sum()),
                   "persona_cells_total": int(part.persona_cells_total.sum())})
pd.DataFrame(out).to_csv(here / "followup2_unlabelled_polarizers.csv", index=False)
cnt = pd.DataFrame(counts).drop(columns="texts_without_but_labelled_via_other_characteristic")
print(cnt.to_string(index=False))
print(pd.DataFrame(out).groupby(["dataset", "minimum", "dimension"]).size())
print(pd.DataFrame(out).groupby(["dataset", "minimum"]).also_polarizer_at_10.sum())

print("\nsupported default alignments per setting and n of the group:")
print(sup.groupby(["minimum"]).apply(lambda x: x.n_texts.describe()[["count", "min", "max"]]).to_string())
print("\nsmall groups (n<44):", len(sm), "group-setting rows; any supported:", int(sm.any_model_supported.sum()))
print(sm.sort_values("highest_lower_bound", ascending=False).head(12).to_string(index=False))
print("supported cells with n<44:", int((sup.n_texts < 44).sum()), "of", len(sup))
print(sup[sup.n_texts < 44][["dataset", "minimum", "characteristic", "group", "model", "n_texts", "kappa", "range"]].to_string(index=False))
