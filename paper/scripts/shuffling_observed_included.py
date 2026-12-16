"""Attribution against chance (Appendix D.3 / Table 16) with the standard permutation reference set: the observed assignment of the raters to the groups is
INCLUDED, q_i = (assignments in which the text is attributed) / (all N! / (n1! n2! ...) assignments).

The exact enumeration of polaudit.shuffling_robustness already stores both versions of q_i for every testable text and characteristic in
new_results/shuffling_robustness/per_pair_chance_probability.csv:
  chance_probability                = (attributed - observed) / (N - 1)   (observed left out; the paper's current numbers)
  chance_probability_with_observed  = attributed / N                      (observed included; the new numbers)
so nothing is re-enumerated here. The Poisson-binomial mean, range and p are computed exactly as in shuffling_robustness.compute_null.

Run from the repository root:  py paper/scripts/shuffling_observed_included.py
Reads  new_results/shuffling_robustness/per_pair_chance_probability.csv and attribution_null_per_characteristic.csv.
Writes new_results/shuffling_robustness/attribution_null_observed_included.csv. Nothing else is changed.
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "polaudit" / "src"))
from polaudit.shuffling_robustness import _assignments, _p_attributed, _poisson_binomial          # the paper's own functions

FOLDER = ROOT / "new_results" / "shuffling_robustness"


def summarise(q: np.ndarray, observed: int) -> dict:
    n = len(q)
    pmf = _poisson_binomial(q)
    cdf = np.cumsum(pmf)
    mean = 100 * float(q.sum()) / n
    return {"chance_mean_pct": round(mean, 2), "chance_low_pct": round(100 * int(np.searchsorted(cdf, 0.025)) / n, 2),
            "chance_high_pct": round(100 * int(np.searchsorted(cdf, 0.975)) / n, 2), "excess_pct": round(100 * observed / n - mean, 2),
            "p": float(min(1.0, pmf[observed:].sum()))}


def sanity_example() -> None:
    """4 annotators rate 1, 1, 5, 5; two men and two women; the men gave the 1s. The groups have sizes 2 + 2."""
    sizes, counts = (2, 2), (2, 0, 0, 0, 2)                      # ratings histogram on the 1-5 scale
    total, p = _assignments(sizes), _p_attributed(sizes, counts, 2)
    attributed, observed = round(p * total), 1                    # the observed assignment (men = 1,1 / women = 5,5) is attributed
    print("sanity example (ratings 1, 1, 5, 5; two men, two women; men gave the 1s)")
    print(f"  N = {total} assignments, attributing assignments = {attributed} (men/women = 1,1/5,5 and 5,5/1,1; the mixed splits 1,5/1,5 are bimodal)")
    print(f"  old, observed excluded: q = ({attributed} - {observed}) / ({total} - 1) = {attributed - observed}/{total - 1} = {(attributed - observed) / (total - 1):.4f}")
    print(f"  new, observed included: q = {attributed}/{total} = {attributed / total:.4f}")
    assert (total, attributed) == (6, 2)


def main() -> None:
    pairs = pd.read_csv(FOLDER / "per_pair_chance_probability.csv", dtype={"item_id": str})
    saved = pd.read_csv(FOLDER / "attribution_null_per_characteristic.csv")
    rows = []
    for (dataset, characteristic), part in pairs.groupby(["dataset", "characteristic"], sort=False):
        observed, n = int(part["observed_attributed"].sum()), len(part)
        old, new = summarise(part["chance_probability"].to_numpy(), observed), summarise(part["chance_probability_with_observed"].to_numpy(), observed)
        meta = saved[(saved.dataset == dataset) & (saved.characteristic == characteristic)].iloc[0]
        # the old version must reproduce the saved file (the check that this script reads the same numbers as the paper)
        assert meta.testable == n and meta.observed_attributed == observed, (dataset, characteristic)
        assert (old["chance_mean_pct"], old["chance_low_pct"], old["chance_high_pct"], old["excess_pct"]) == (meta.chance_mean_pct, meta.chance_ci_low_pct, meta.chance_ci_high_pct, meta.excess_pct), (dataset, characteristic, old)
        assert abs(old["p"] - meta.p) <= 1e-9 * max(1.0, abs(meta.p)) + 1e-300, (dataset, characteristic, old["p"], meta.p)
        rows.append({"dataset": dataset, "characteristic": characteristic, "type": meta.type, "n_groups": meta.n_groups, "testable_n": n, "attributed_k": observed,
                     "observed_pct": round(100 * observed / n, 2),
                     **{f"{k}_old_excluded": v for k, v in old.items()}, **{f"{k}_new_included": v for k, v in new.items()},
                     "chance_mean_change_pp": round(new["chance_mean_pct"] - old["chance_mean_pct"], 2), "p_ratio_new_over_old": new["p"] / old["p"] if old["p"] > 0 else np.nan,
                     "significant_old_p<0.05": old["p"] < 0.05, "significant_new_p<0.05": new["p"] < 0.05})
    out = pd.DataFrame(rows)
    out.to_csv(FOLDER / "attribution_null_observed_included.csv", index=False, encoding="utf-8")
    sanity_example()
    pd.set_option("display.width", 250)
    show = out[["dataset", "characteristic", "testable_n", "attributed_k", "observed_pct", "chance_mean_pct_old_excluded", "chance_mean_pct_new_included",
                "chance_low_pct_new_included", "chance_high_pct_new_included", "excess_pct_old_excluded", "excess_pct_new_included", "p_old_excluded", "p_new_included"]]
    print("\n" + show.to_string(index=False, float_format=lambda v: f"{v:.4g}" if abs(v) < 0.001 else f"{v:.3f}" if abs(v) < 1 else f"{v:.2f}"))
    print("\nstatus p<0.05 changes:", out[out["significant_old_p<0.05"] != out["significant_new_p<0.05"]][["dataset", "characteristic", "p_old_excluded", "p_new_included"]].to_dict("records"))
    print("largest change in chance mean (pp):", out.loc[out.chance_mean_change_pp.abs().idxmax(), ["dataset", "characteristic", "chance_mean_change_pp"]].to_dict())
    print("written:", FOLDER / "attribution_null_observed_included.csv")


if __name__ == "__main__":
    main()
