"""newer_default.tex and newer_invariance.tex: the tabular of paper/scripts/make_tables.py::kappa_default_pivot for GPT-5.4 and Gem-3.5.
Saved results only (tables_and_figures/results/kappa_by_group_six_models_both_prompts.csv). Only the tabular is written."""
import sys, re
sys.dont_write_bytecode = True
from pathlib import Path
HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
sys.path.insert(0, str(ROOT / "polaudit" / "src"))
import importlib.util
import pandas as pd
from polaudit.kappa_groups import _excludes_zero

spec = importlib.util.spec_from_file_location("make_tables", ROOT / "paper" / "scripts" / "make_tables.py")
mt = importlib.util.module_from_spec(spec); spec.loader.exec_module(mt)
NEW = [("gpt54mini", "GPT-5.4"), ("gemini35lite", "Gem-3.5")]
EXPECTED = {"baseline": {"gpt54mini": 4, "gemini35lite": 6}, "scd": {"gpt54mini": 5, "gemini35lite": 8}}
src = pd.read_csv(ROOT / "new_results" / "reviewer_checks" / "04_new_models" / "tables_and_figures" / "results" / "kappa_by_group_six_models_both_prompts.csv")
mt.MODELS = NEW
stage = HERE / "_input"
ok = True
for prompt, out in (("baseline", "newer_default.tex"), ("scd", "newer_invariance.tex")):
    folder = stage / "new_results" / "kappa" / "default"            # kappa_default_pivot reads <ROOT>/new_results/kappa/default/kappa_by_group.csv
    folder.mkdir(parents=True, exist_ok=True)
    part = src[(src.prompt == prompt) & src.model.isin([m for m, _ in NEW])]
    part.to_csv(folder / "kappa_by_group.csv", index=False)
    mt.ROOT = stage
    t = mt.kappa_default_pivot()
    assert t.count("{@{}lllrcccc@{}}") == 1 and "\\cmidrule(lr){2-8}" in t
    t = t.replace("{@{}lllrcccc@{}}", "{@{}lllrcc@{}}").replace("\\cmidrule(lr){2-8}", "\\cmidrule(lr){2-6}")   # two model columns instead of four: the only change
    (HERE / out).write_text(t + "\n", encoding="utf-8")
    # Step 3: the highlighted cells are exactly the supported ones
    for j, (m, short) in enumerate(NEW):
        marked = 0
        for line in t.splitlines():
            if line.endswith("\\\\") and "Toxic" not in line and "\\toprule" not in line and "Dataset" not in line:
                cells = [c.strip() for c in line[:-2].split(" & ")]
                cell = cells[-2 + j]
                marked += cell.startswith(("\\aln{", "\\mis{"))
        got = int((part[part.model == m].apply(lambda r: _excludes_zero(r.ci_low, r.ci_high), axis=1)).sum())
        good = marked == got == EXPECTED[prompt][m]
        ok &= good
        print(f"{out:20s} {short:8s} highlighted cells {marked}  supported in data {got}  expected {EXPECTED[prompt][m]}  {'OK' if good else 'DIFFERENT'}")
    assert not any(n in t for n in ("ChatGPT", "DeepSeek", "Gemini", "Mistral", "\\begin{table}", "\\caption", "\\label"))
print("ALL COUNTS MATCH" if ok else "COUNTS DIFFER: STOP")
