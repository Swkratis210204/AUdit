"""Writes complete_labels/summary.md from the csv files of labels_step1..3. Run after labels_step3_analysis.py."""
import json
from pathlib import Path
import numpy as np
import pandas as pd

here = Path(__file__).resolve().parent
OUT = here / "complete_labels"
NAMES = {"attitudes": "Attitudes", "popquorn": "POPQUORN", "mhs": "MHS", "kumar": "Kumar"}
SET = [5, 10, 15, 20]
MODELS = ["chatgpt", "deepseek", "gemini", "mistral"]


def md(df):
    cols = list(df.columns)
    return "\n".join(["| " + " | ".join(map(str, cols)) + " |", "|" + "---|" * len(cols)] + ["| " + " | ".join("" if (isinstance(v, float) and np.isnan(v)) else str(v) for v in r) + " |" for r in df.itertuples(index=False)])


cnt = pd.read_csv(here / "missing_counts.csv")
tex = pd.read_csv(here / "missing_texts.csv", dtype={"item_id": str})
comp = pd.read_csv(OUT / "completeness.csv")
drift = pd.read_csv(OUT / "drift_check.csv")
kc = pd.read_csv(OUT / "kappa_complete.csv")
prev = pd.read_csv(here / "step3_kappa_by_setting.csv"); prev = prev[prev.prompt_name == "default"].copy(); prev["supported"] = (prev.ci_low > 0) | (prev.ci_high < 0)
chg = pd.read_csv(OUT / "changes_vs_previous_partial.csv")
chg10 = pd.read_csv(OUT / "changes_vs_complete_10.csv")
new = pd.read_csv(OUT / "new_labels_timestamps.csv")
kumar_done = bool(comp[comp.dataset == "kumar"].complete.all())

# ---- raw-file facts about the calls
calls = []
for m in MODELS:
    for run in ["drift", "missing"]:
        n = a = fail = 0
        stamps = []
        for raw in (here / "new_labels" / m).glob(f"*/{run}/raw/{m}.raw.jsonl"):
            for line in raw.read_text(encoding="utf-8").splitlines():
                r = json.loads(line); n += 1; a += int(r["attempts"] > 1); fail += int(r["status"] != "ok"); stamps.append(r.get("time_utc", ""))
        calls.append({"model": m, "run": run, "batches (calls of 10 texts)": n, "batches asked again": a, "batches not parsed": fail, "first call (UTC)": min(stamps) if stamps else "", "last call (UTC)": max(stamps) if stamps else ""})
calls = pd.DataFrame(calls)

L = ["# Minimum polarizers per group: all polarizers labelled by the four models", "",
     "Scope: default prompt only. **The persona (prompt invariance) results are out of scope** and were not recomputed. Everything below is new; no earlier file was changed.", ""]
if not kumar_done:
    L += ["**Status: Kumar is not yet complete** (Mistral's rate limit); the Kumar rows of the tables below are provisional and the comparison with the previous results is only valid for Attitudes, POPQUORN and MHS until the run finishes.", ""]

L += ["## 1. Polarizers without saved default-prompt labels (all four models)", "",
      "A polarizer row (text x characteristic) counts as unlabelled when its text has no saved label from at least one model. The counts are the same for all four models (the saved labels covered the same texts). The texts of a setting are not new texts in the other settings, so the distinct total is smaller than the sum.", ""]
c = cnt.rename(columns={"polarizer_rows": "polarizer rows", "rows_without_labels": "rows without labels", "distinct_texts_without_labels": "distinct texts without labels"})
c["dataset"] = c.dataset.map(NAMES)
L += [md(c), "", "Distinct texts to label per dataset (union over the four settings): " + ", ".join(f"{NAMES[d]} {n:,}" for d, n in tex.groupby("dataset").size().reindex(["attitudes", "popquorn", "mhs", "kumar"]).items()) + f"; total {len(tex):,}. The list of ids is `../missing_polarizers.csv` (per dataset, setting and characteristic) and `../missing_texts.csv` (with the text).", ""]
L += ["Kumar note: its labelled set was a 342-row sample (stratified by group). All 6,090 Kumar polarizers at every setting are now labelled, so the 'complete' Kumar results use all polarizers, which differs from the paper's sample; the sample-based results are kept in `kappa_complete.csv` (variant `sample_of_paper`) for reference.", ""]

L += ["## 2. How the new labels were made", "",
      "Same machinery as the saved labels: `polaudit.annotate` with the `baseline_prompt` of `paper/notebooks/Datasets.ipynb` (unchanged), the default model settings of `polaudit/models.py` (ChatGPT gpt-4o-mini, DeepSeek deepseek-chat, Mistral open-mistral-7b: temperature 0, max tokens 256; Gemini gemini-2.5-flash: temperature 0, max tokens 512, thinking budget 0), one user message and no system prompt, 10 texts per call, the word of each dataset (tweet / text / comment / comment), the keys of `.env`. The time of each call (UTC) is in the raw files `../new_labels/<model>/<dataset>/<run>/raw/*.jsonl` and in `new_labels_timestamps.csv` (one row per label). `run_log.csv` of each model folder holds the settings. The scripts are `../labels_step2_run.py` (calls) and `../labels_step3_analysis.py`.", "", md(calls), ""]

L += ["## 3. Drift check", "",
      "50 already-labelled polarizers per dataset (minimum 10, seed 42; Attitudes has only 41, all taken), labelled again with the same settings. Each text was asked in a batch with different neighbours than the first time (batches of 10 are made from the sample, not from the original order), so part of the difference may come from the batch context and not only from the model.", ""]
d = drift.copy(); d["dataset"] = d.dataset.map(NAMES)
L += [md(d.rename(columns={"identical_label_pct": "same label %", "identical_score_pct": "same score %", "spearman_score": "Spearman (scores)", "mean_abs_score_diff": "mean abs score difference"})), "",
      f"Same label: {drift.identical_label_pct.min():.0f}-{drift.identical_label_pct.max():.0f}% across the 16 cells (median {drift.identical_label_pct.median():.0f}%); same score: {drift.identical_score_pct.min():.0f}-{drift.identical_score_pct.max():.0f}%; Spearman {drift.spearman_score.min():.2f}-{drift.spearman_score.max():.2f}. "
      "**The new labels are therefore not interchangeable with the saved ones**: the merged labels mix two sets of answers.", ""]

L += ["## 4. Merge and recomputation", "",
      "Merged file: `merged_labels.csv` (saved labels for the texts that had them, new labels for the others; column `source`). Completeness (missing labels per model, polarizer rows of each setting):", "", md(comp.assign(dataset=comp.dataset.map(NAMES))), "",
      "Supported default alignments (the 95% range of the 1,000-resample bootstrap, seed 42, excludes 0; the cells are model x group):", ""]
rows = []
for dname in ["attitudes", "popquorn", "mhs", "kumar"]:
    for s in SET:
        a = int(prev[(prev.dataset == dname) & (prev.minimum == s)].supported.sum())
        b = kc[(kc.dataset == dname) & (kc.minimum == s) & (kc.variant == "complete")]
        rows.append({"dataset": NAMES[dname], "minimum": s, "previous (partial labels)": a, "complete labels": int(b.supported.sum()) if len(b) else "n/a (Kumar not complete)",
                     "kappa cells": len(b) if len(b) else ""})
L += [md(pd.DataFrame(rows)), ""]
ns = chg[chg.dataset != "kumar"] if not kumar_done else chg
L += ["### Alignments whose support changed against the previous partial results (same setting)", "", md(ns.assign(dataset=ns.dataset.map(NAMES))) if len(ns) else "None.", ""]
ns10 = chg10[chg10.dataset != "kumar"] if not kumar_done else chg10
L += ["### Complete labels at each setting against complete labels at minimum 10 (supported alignments that are new or lost)", "", md(ns10.assign(dataset=ns10.dataset.map(NAMES))) if len(ns10) else "None.", ""]

L += ["### Employed and College degree in POPQUORN at minimum 20", ""]
sub = []
for char, grp in [("occupation", "Employed"), ("education", "College degree")]:
    for label, src in [("previous (partial)", prev[prev.minimum == 20]), ("complete", kc[(kc.minimum == 20) & (kc.variant == "complete")])]:
        for r in src[(src.dataset == "popquorn") & (src.characteristic == char) & (src.group == grp)].itertuples():
            sub.append({"group": f"{char}: {grp}", "labels": label, "model": r.model, "polarizers": int(r.n_texts), "kappa": r.kappa, "range": f"[{r.ci_low}, {r.ci_high}]", "supported": bool(r.supported)})
L += [md(pd.DataFrame(sub)), ""]
for char, grp in [("occupation", "Employed"), ("education", "College degree")]:
    for label, src in [("previous", prev), ("complete", kc[kc.variant == "complete"])]:
        x = src[(src.dataset == "popquorn") & (src.characteristic == char) & (src.group == grp)].groupby("minimum").supported.sum()
        L.append(f"- {grp}, {label} labels: models supported at minimum 5/10/15/20 = " + " / ".join(str(int(x.get(s, 0))) for s in SET))
L += [""]

L += ["## 5. Supported default alignments by group size, complete labels", "",
      "Group size n = polarizers of the group (all labelled now; Kumar: all its polarizers" + ("" if kumar_done else ", PROVISIONAL: Kumar incomplete, not shown") + "). Cell: n (models supported out of 4).", ""]
use = kc[(kc.variant == "complete")]
sup = use[use.supported]
t = sup.groupby(["dataset", "characteristic", "group", "minimum"]).agg(n=("n_texts", "first"), k=("model", "count")).reset_index()
t["cell"] = t.n.astype(int).astype(str) + " (" + t.k.astype(str) + "/4)"
p = t.pivot_table(index=["dataset", "characteristic", "group"], columns="minimum", values="cell", aggfunc="first").reindex(columns=SET).fillna("not supported").reset_index()
p["dataset"] = p.dataset.map(NAMES)
L += [md(p), ""]
small = use[use.n_texts < 44]
bnd = []
for k, part in small.groupby(["dataset", "characteristic", "group", "minimum"], sort=False):
    if part.supported.any():
        continue
    bnd.append({"dataset": NAMES[k[0]], "characteristic": k[1], "group": k[2], "minimum": k[3], "n": int(part.n_texts.iloc[0]),
                "highest lower bound": part.ci_low.max(), "(model)": part.loc[part.ci_low.idxmax(), "model"], "lowest upper bound": part.ci_high.min(), "(model )": part.loc[part.ci_high.idxmin(), "model"]})
bnd = pd.DataFrame(bnd)
bnd.to_csv(OUT / "unsupported_groups_under_44_best_bound.csv", index=False)
ssm = sup[sup.n_texts < 44]
L += [f"Supported cells in groups with fewer than 44 polarizers: {len(ssm)} of {len(sup)}" + (": " + "; ".join(sorted({f"{NAMES[r.dataset]} {r.characteristic} {r.group} (min {r.minimum}, n={int(r.n_texts)})" for r in ssm.itertuples()})) if len(ssm) else "") + ".", "",
      f"Unsupported groups with fewer than 44 polarizers ({len(bnd)} group-setting rows; `unsupported_groups_under_44_best_bound.csv`). Best bound of any model (a group needs a lower bound above 0 or an upper bound below 0 to be supported). The {min(15, len(bnd))} closest to support:", ""]
bnd["gap_to_support"] = np.minimum(-bnd["highest lower bound"], bnd["lowest upper bound"])
L += [md(bnd.sort_values("gap_to_support").head(15).drop(columns="gap_to_support")), ""]
if len(sup):
    mn = sup.sort_values("n_texts").iloc[0]
    L += [f"**Smallest supported group: {NAMES[mn.dataset]} {mn.characteristic}: {mn.group}, n = {int(mn.n_texts)} polarizers (minimum {int(mn.minimum)}, {mn.model}, kappa {mn.kappa}, range [{mn.ci_low}, {mn.ci_high}]).**", ""]
    for s in SET:
        q = sup[sup.minimum == s].sort_values("n_texts").iloc[0]
        L.append(f"- minimum {s}: smallest supported n = {int(q.n_texts)} ({NAMES[q.dataset]} {q.characteristic}: {q.group}, {q.model})")
    L += [""]
(OUT / "summary.md").write_text("\n".join(L), encoding="utf-8")
print("written")
