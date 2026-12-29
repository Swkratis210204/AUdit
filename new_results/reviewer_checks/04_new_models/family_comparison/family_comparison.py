"""Supported alignments of the six models and the old-vs-new comparison within a model family. Saved results only: no API call, no labeling.
Input: ../tables_and_figures/results/kappa_by_group_six_models_both_prompts.csv (kappa, 95% range from 1,000 resamples of the polarizers, minimum 10
polarizers per group, Kumar = the 342-row sample; its four-model part equals the paper's tables with difference 0, see 07 step1_verify.py).
Rule: supported = the range (as written to 4 decimals) lies strictly above or below 0 (polaudit.kappa_groups._excludes_zero)."""
import sys
sys.dont_write_bytecode = True
from pathlib import Path
HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
sys.path.insert(0, str(ROOT / "polaudit" / "src"))
import pandas as pd
from polaudit.kappa_groups import _excludes_zero

SRC = ROOT / "new_results" / "reviewer_checks" / "04_new_models" / "tables_and_figures" / "results" / "kappa_by_group_six_models_both_prompts.csv"
MODELS = ["chatgpt", "deepseek", "gemini", "mistral", "gpt54mini", "gemini35lite"]
NAME = {"chatgpt": "ChatGPT", "deepseek": "DeepSeek", "gemini": "Gemini", "mistral": "Mistral", "gpt54mini": "GPT-5.4", "gemini35lite": "Gem-3.5"}
PROMPT = {"baseline": "default", "scd": "invariance"}
DS = ["attitudes", "popquorn", "mhs", "kumar"]
EXPECTED = {"default": dict(zip(MODELS, [6, 5, 6, 6, 4, 6])), "invariance": dict(zip(MODELS, [9, 5, 7, 10, 5, 8]))}
KEY = ["dataset", "characteristic", "group"]

d = pd.read_csv(SRC)
d["prompt"] = d["prompt"].map(PROMPT)
d["supported"] = [_excludes_zero(l, h) for l, h in zip(d.ci_low, d.ci_high)]
d["sign"] = ["alignment" if k > 0 else "misalignment" for k in d.kappa]
d["m"] = d.model.map(MODELS.index); d["dd"] = d.dataset.map(DS.index)

# Step 1
s = d[d.supported].sort_values(["prompt", "m", "dd", "characteristic", "group"], ascending=[False, True, True, True, True])
s = s.assign(model=s.model.map(NAME), n_polarizers=s.n_texts)[["prompt", "model", "dataset", "characteristic", "group", "kappa", "ci_low", "ci_high", "n_polarizers", "sign"]]
s.to_csv(HERE / "supported_alignments.csv", index=False, encoding="utf-8")

# Step 2: the counts must match before anything else is built
bad = []
print("STEP 2: supported (model, group) pairs per model (misalignments included)")
for prompt in ["default", "invariance"]:
    got = d[(d.prompt == prompt) & d.supported].groupby("model").size().reindex(MODELS, fill_value=0)
    for m in MODELS:
        ok = int(got[m]) == EXPECTED[prompt][m]
        bad += [] if ok else [(prompt, m, int(got[m]), EXPECTED[prompt][m])]
        print(f"  {prompt:10s} {NAME[m]:9s} got {int(got[m]):2d} expected {EXPECTED[prompt][m]:2d} {'OK' if ok else 'DIFFERENT'}")
if bad:
    print("STOP: counts differ:", bad); sys.exit(1)
print("  all 12 counts match; misalignments among them:", int((s.sign == "misalignment").sum()), "\n")

# Step 3
rows = []
for prompt in ["default", "invariance"]:
    for family, old, new in (("ChatGPT vs GPT-5.4", "chatgpt", "gpt54mini"), ("Gemini vs Gem-3.5", "gemini", "gemini35lite")):
        p = d[d.prompt == prompt]
        o = p[p.model == old].set_index(KEY); n = p[p.model == new].set_index(KEY)
        for k in o.index[o.supported | n.supported.reindex(o.index)]:
            ro, rn = o.loc[k], n.loc[k]
            status = "in both" if ro.supported and rn.supported else ("only old" if ro.supported else "only new")
            rows.append({"prompt": prompt, "family": family, "dataset": k[0], "characteristic": k[1], "group": k[2],
                         "kappa_old": ro.kappa, "ci_old": f"[{ro.ci_low:.4f}, {ro.ci_high:.4f}]", "kappa_new": rn.kappa, "ci_new": f"[{rn.ci_low:.4f}, {rn.ci_high:.4f}]",
                         "status": status, "supported_old": bool(ro.supported), "supported_new": bool(rn.supported), "n_polarizers": int(ro.n_texts)})
fam = pd.DataFrame(rows)
fam["dd"] = fam.dataset.map(DS.index)
fam = fam.sort_values(["prompt", "family", "status", "dd", "characteristic", "group"], ascending=[False, True, True, True, True, True]).drop(columns="dd")
fam.to_csv(HERE / "family_comparison.csv", index=False, encoding="utf-8")

# Step 4
summ = (fam.assign(one=1).pivot_table(index=["prompt", "family"], columns="status", values="one", aggfunc="sum", fill_value=0).reindex(columns=["in both", "only old", "only new"], fill_value=0))
summ.insert(0, "alignments_new", summ["in both"] + summ["only new"]); summ.insert(0, "alignments_old", summ["in both"] + summ["only old"])
summ = summ.reset_index().sort_values(["prompt", "family"], ascending=[False, True])
summ.to_csv(HERE / "family_summary.csv", index=False)
print("STEP 4: per prompt and family (old = ChatGPT / Gemini, new = GPT-5.4 / Gem-3.5)")
print(summ.to_string(index=False), "\n")
print("STEP 3 (printed): groups supported in at least one model of the pair")
for (prompt, family), g in fam.groupby(["prompt", "family"], sort=False):
    print(f"\n{prompt} | {family}")
    for r in g.itertuples():
        print(f"  {r.status:9s} {r.dataset:9s} {r.characteristic:11s} {r.group:34s} old {r.kappa_old:6.2f} {r.ci_old:19s} new {r.kappa_new:6.2f} {r.ci_new}")

# Step 5
lines = []
for prompt in ["default", "invariance"]:
    lines.append(f"===== {prompt.upper()} PROMPT: supported alignments (95% range of kappa excludes 0; kappa [range]; n = polarizers) =====")
    for m in MODELS:
        part = s[(s.prompt == prompt) & (s.model == NAME[m])]
        lines.append(f"\n{NAME[m]}: {len(part)} supported ({int((part.sign == 'alignment').sum())} alignments, {int((part.sign == 'misalignment').sum())} misalignments)")
        for r in part.itertuples():
            lines.append(f"  {r.dataset:9s} {r.characteristic:11s} {r.group:34s} n={r.n_polarizers:<3d} {r.kappa:6.2f} [{r.ci_low:.4f}, {r.ci_high:.4f}]" + ("  (misalignment)" if r.sign == "misalignment" else ""))
    lines.append("")
text = "\n".join(lines)
(HERE / "supported_alignments_tables.txt").write_text(text + "\n", encoding="utf-8")
print("\nSTEP 5\n" + text)
