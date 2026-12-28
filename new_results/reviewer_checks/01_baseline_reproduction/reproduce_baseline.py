"""Step 1 of the reviewer checks: reproduce the paper's baseline (23 supported default alignments). Stops with an error when it does not match.
Run from the repository root:  py new_results/reviewer_checks/01_baseline_reproduction/reproduce_baseline.py"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import pandas as pd
from checks_common import RESULTS, KEYS, load_blocks, paper_cells

blocks, cover = load_blocks()
cells = paper_cells(blocks)
saved = pd.read_csv(RESULTS / "kappa" / "default" / "kappa_by_group.csv")
saved = saved[saved["prompt"] == "baseline"][KEYS + ["n_texts", "kappa", "ci_low", "ci_high"]]
mg = cells.merge(saved, on=KEYS, how="outer", suffixes=("", "_saved"), indicator=True)
both = mg[mg["_merge"] == "both"]
saved_supported = ((saved["ci_low"] > 0) | (saved["ci_high"] < 0))
check = pd.DataFrame([{
    "cells_recomputed": len(cells), "cells_saved": len(saved), "only_in_recomputed": int((mg["_merge"] == "left_only").sum()), "only_in_saved": int((mg["_merge"] == "right_only").sum()),
    "max_abs_diff_kappa": float((both["kappa"] - both["kappa_saved"]).abs().max()), "max_abs_diff_ci_low": float((both["ci_low"] - both["ci_low_saved"]).abs().max()),
    "max_abs_diff_ci_high": float((both["ci_high"] - both["ci_high_saved"]).abs().max()), "n_texts_equal": bool((both["n_texts"] == both["n_texts_saved"]).all()),
    "supported_recomputed": int(cells["supported"].sum()), "supported_saved": int(saved_supported.sum())}])
per_ds = cells.groupby("dataset")["supported"].sum().reindex(["popquorn", "kumar", "attitudes", "mhs"])
print(cover.to_string(index=False)); print(check.to_string(index=False)); print(per_ds.to_string())
expected = {"popquorn": 6, "kumar": 17, "attitudes": 0, "mhs": 0}
ok = (check.loc[0, "max_abs_diff_kappa"] == 0 and check.loc[0, "max_abs_diff_ci_low"] == 0 and check.loc[0, "max_abs_diff_ci_high"] == 0
      and check.loc[0, "only_in_recomputed"] == 0 and check.loc[0, "only_in_saved"] == 0 and check.loc[0, "n_texts_equal"]
      and check.loc[0, "supported_recomputed"] == 23 and all(int(per_ds[k]) == v for k, v in expected.items()))
print("BASELINE REPRODUCED" if ok else "BASELINE DOES NOT MATCH")
here = Path(__file__).resolve().parent
cover.to_csv(here / "polarizer_coverage.csv", index=False)
check.to_csv(here / "baseline_check.csv", index=False)
cells.to_csv(here / "baseline_cells_recomputed.csv", index=False)
sys.exit(0 if ok else 1)
