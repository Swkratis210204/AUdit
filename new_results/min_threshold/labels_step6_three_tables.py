"""Three tables for the reply to the area chair; reads only csv files of this folder. Writes complete_labels/three_tables.md (new file)."""
import ast
from pathlib import Path
import pandas as pd

here = Path(__file__).resolve().parent
OUT = here / "complete_labels"
N = {"attitudes": "Attitudes", "popquorn": "POPQUORN", "mhs": "MHS", "kumar": "Kumar"}
g, pol = pd.read_csv(here / "groups.csv"), pd.read_csv(here / "polarizers.csv", dtype={"item_id": str})
prev = pd.read_csv(here / "step3_kappa_by_setting.csv"); prev = prev[prev.prompt_name == "default"]
kc = pd.read_csv(OUT / "kappa_complete.csv"); kc = kc[kc.variant == "complete"]
given = pd.read_csv(here.parent / "aposteriori_for_models.csv", dtype={"item_id": str})


def md(df):
    c = list(df.columns)
    return "\n".join(["| " + " | ".join(c) + " |", "|" + "---|" * len(c)] + ["| " + " | ".join(map(str, r)) + " |" for r in df.itertuples(index=False)])


L = ["# Three tables", "", "## 1. Groups kept and removed, and polarizers, at minimum 5, 10, 15, 20", "",
     "Polarizers = text x characteristic rows. Groups kept are listed per characteristic; 'removed' lists the groups taken out, with their polarizers at the start in brackets. "
     "A characteristic marked (thin) has every group below the minimum, so nothing is removed there (as the double dagger in the paper).", ""]
for d in ["attitudes", "popquorn", "mhs", "kumar"]:
    rows = []
    for m in [5, 10, 15, 20]:
        part = g[(g.dataset == d) & (g.minimum == m)]
        kept, removed = [], []
        for dim, x in part.groupby("dimension", sort=False):
            k = [str(r.group) for r in x[~x.removed].itertuples()]
            kept.append(f"{dim}{' (thin)' if x.still_thin.any() else ''}: {', '.join(k)}")
            removed += [f"{dim}: {r.group} ({int(r.polarizers_at_start)})" for r in x[x.removed].itertuples()]
        rows.append({"minimum": m, "groups kept (n)": int((~part.removed).sum()), "groups kept": "; ".join(kept), "groups removed": "; ".join(removed) or "none",
                     "polarizers": int(((pol.dataset == d) & (pol.minimum == m)).sum()), "distinct texts": pol[(pol.dataset == d) & (pol.minimum == m)].item_id.nunique()})
    L += [f"### {N[d]}", "", md(pd.DataFrame(rows)), ""]

L += ["## 2. Supported default alignments per setting: old labels alone against all labels", "",
      "'Old labels alone' = only the polarizers that already had the saved labels (the earlier partial results); 'all labels' = old and new labels pooled (complete). "
      "Cells = model x group. At minimum 10 every polarizer already had saved labels, so both columns are the same there.", ""]
rows = []
for d in ["attitudes", "popquorn", "mhs"]:
    for m in [5, 10, 15, 20]:
        a = prev[(prev.dataset == d) & (prev.minimum == m)]; b = kc[(kc.dataset == d) & (kc.minimum == m)]
        rows.append({"dataset": N[d], "minimum": m, "supported, old labels alone": int(((a.ci_low > 0) | (a.ci_high < 0)).sum()), "cells (old)": len(a),
                     "supported, all labels": int(((b.ci_low > 0) | (b.ci_high < 0)).sum()), "cells (all)": len(b)})
L += [md(pd.DataFrame(rows)), ""]

L += ["## 3. Kumar", ""]
k = g[g.dataset == "kumar"]
sets = {m: set(zip(pol[(pol.dataset == "kumar") & (pol.minimum == m)].dimension, pol[(pol.dataset == "kumar") & (pol.minimum == m)].item_id)) for m in [5, 10, 15, 20]}
same = all(sets[m] == sets[10] for m in sets)
small = k[k.minimum == 10].sort_values("polarizers_final").iloc[0]
samp = given[given.dataset == "kumar"]
keys = set(zip(samp.dimension, samp.item_id))
sample_per_group = prev[(prev.dataset == "kumar") & (prev.minimum == 10)].drop_duplicates(["characteristic", "group"])[["characteristic", "group", "n_texts"]].sort_values("n_texts")
same_sample = all(prev[(prev.dataset == "kumar") & (prev.minimum == m)].drop_duplicates(["characteristic", "group"]).set_index(["characteristic", "group"]).n_texts.equals(
    prev[(prev.dataset == "kumar") & (prev.minimum == 10)].drop_duplicates(["characteristic", "group"]).set_index(["characteristic", "group"]).n_texts) for m in [5, 15, 20])
L += [f"- Smallest group in the full dataset: {small.group} ({small.dimension}) with {int(small.polarizers_final)} polarizers (smallest over all 13 groups at minimum 10; the same at the other settings: {sorted({int(k[k.minimum == m].polarizers_final.min()) for m in [5, 10, 15, 20]})}).",
      f"- Smallest group in the 342-row sample: {sample_per_group.iloc[0].group} ({sample_per_group.iloc[0].characteristic}) with {int(sample_per_group.iloc[0].n_texts)} polarizers (the sample takes at least 50 rows per group).",
      f"- The set of Kumar polarizers (dimension, text) is identical at 5, 10, 15 and 20: {same} (6,090 rows each: {[len(sets[m]) for m in sets]}); the 342 sample rows are all among them: {keys <= sets[10]}.",
      f"- The sample's group sizes are identical at every setting: {same_sample}.", ""]
(OUT / "three_tables.md").write_text("\n".join(L), encoding="utf-8")
print("\n".join(L))
