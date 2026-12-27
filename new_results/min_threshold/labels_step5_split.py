"""Follow-up: the cells (Attitudes, POPQUORN, MHS; default prompt) whose supported status at minimum 5, 15 or 20 differs from minimum 10 (complete labels), recomputed
separately on the polarizers with the originally saved labels and on those with the new labels. Same kappa and bootstrap as before (1,000 resamples of the texts
of the part, seed 42). No API call, Kumar not touched, nothing existing is changed. Writes complete_labels/split_old_new.csv and split_old_new.md."""
import ast, sys
from pathlib import Path
import numpy as np
import pandas as pd

here = Path(__file__).resolve().parent
root = here.parents[1]
OUT = here / "complete_labels"
sys.path.insert(0, str(root / "polaudit" / "src"))
from polaudit.kappa_groups import MODELS, THRESHOLD, _tables_of_block

pol = pd.read_csv(here / "polarizers.csv", dtype={"item_id": str})
pol["group_label"] = pol["group_label"].map(ast.literal_eval)
merged = pd.read_csv(OUT / "merged_labels.csv", dtype={"item_id": str})
kc = pd.read_csv(OUT / "kappa_complete.csv")
chg = pd.read_csv(OUT / "changes_vs_complete_10.csv")
chg = chg[chg.dataset != "kumar"]
score = {(d, m): g.drop_duplicates("item_id").set_index("item_id")["score"] for (d, m), g in merged.groupby(["dataset", "model"])}
saved = {d: set.intersection(*(set(g[g.source == "saved"].item_id) for _, g in part.groupby("model"))) for d, part in merged.groupby("dataset")}


def cell(dataset, setting, dim, group, model, subset):
    """kappa, range and n of one cell on the polarizers of the characteristic at the setting that belong to ``subset`` ('all', 'old' or 'new')."""
    part = pol[(pol.dataset == dataset) & (pol.minimum == setting) & (pol.dimension == dim)].sort_values("item_id", kind="stable").reset_index(drop=True)
    if subset != "all":
        is_old = part.item_id.isin(saved[dataset])
        part = part[is_old if subset == "old" else ~is_old].reset_index(drop=True)
    gl = sorted({str(g) for lab in part.group_label for g in lab})
    if group not in gl:
        return {"n": 0, "kappa": np.nan, "lo": np.nan, "hi": np.nan, "supported": False}
    n = len(part)
    present, position = np.zeros((n, len(gl))), np.zeros((n, len(gl)))
    for i, lab in enumerate(part.group_label):
        for g, v in lab.items():
            present[i, gl.index(str(g))], position[i, gl.index(str(g))] = 1.0, 1.0 if v == "toxic" else 0.0
    block = {"n": n, "groups": gl, "present": present, "position": position, "scd": {m: np.zeros((n, len(gl))) for m in MODELS},
             "baseline": {m: (score[(dataset, m)].loc[part.item_id].to_numpy() >= THRESHOLD).astype(float) for m in MODELS}}
    r = [x for x in _tables_of_block(dataset, dim, block, MODELS, 1000, 42)[0] if x["prompt"] == "baseline" and x["model"] == model and x["group"] == group][0]
    return {"n": r["n_texts"], "kappa": r["kappa"], "lo": r["ci_low"], "hi": r["ci_high"], "supported": bool(r["ci_low"] > 0 or r["ci_high"] < 0)}


rows = []
for r in chg.itertuples():
    out = {"setting": r.minimum, "change vs minimum 10 (all texts)": r.change, "dataset": r.dataset, "characteristic": r.characteristic, "group": r.group, "model": r.model}
    for sub in ["all", "old", "new"]:
        c = cell(r.dataset, r.minimum, r.characteristic, r.group, r.model, sub)
        out.update({f"n_{sub}": c["n"], f"kappa_{sub}": c["kappa"], f"range_{sub}": "-" if np.isnan(c["lo"]) else f"[{c['lo']}, {c['hi']}]", f"supported_{sub}": c["supported"]})
    c10 = cell(r.dataset, 10, r.characteristic, r.group, r.model, "all")
    out.update({"n_at_10": c10["n"], "kappa_at_10": c10["kappa"], "range_at_10": "-" if np.isnan(c10["lo"]) else f"[{c10['lo']}, {c10['hi']}]", "supported_at_10": c10["supported"]})
    rows.append(out)
t = pd.DataFrame(rows)
# check: the 'all' part is the complete-label result of the earlier table
ref = kc[kc.variant == "complete"].set_index(["dataset", "characteristic", "group", "model", "minimum"])
assert all(abs(ref.loc[(x.dataset, x.characteristic, x.group, x.model, x.setting), "kappa"] - x.kappa_all) < 1e-9 and ref.loc[(x.dataset, x.characteristic, x.group, x.model, x.setting), "n_texts"] == x.n_all for x in t.itertuples())
t.to_csv(OUT / "split_old_new.csv", index=False)


def f(v): return "-" if pd.isna(v) else (f"{v:.3f}" if isinstance(v, float) else str(v))
lines = ["| setting | change vs 10 | dataset | group | model | n at 10: kappa [range] | all: n, kappa [range], supported | old labels: n, kappa [range], supported | new labels: n, kappa [range], supported |", "|---|---|---|---|---|---|---|---|---|"]
for x in t.itertuples():
    mark = lambda s: "yes" if s else "no"
    lines.append(f"| {x.setting} | {x._2} | {x.dataset} | {x.characteristic}: {x.group} | {x.model} | {x.n_at_10}: {f(x.kappa_at_10)} {x.range_at_10} ({mark(x.supported_at_10)}) | "
                 f"{x.n_all}: {f(x.kappa_all)} {x.range_all} ({mark(x.supported_all)}) | {x.n_old}: {f(x.kappa_old)} {x.range_old} ({mark(x.supported_old)}) | {x.n_new}: {f(x.kappa_new)} {x.range_new} ({mark(x.supported_new)}) |")
(OUT / "split_old_new.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
print("\n".join(lines))
