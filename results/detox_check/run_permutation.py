"""Step 5: the exact permutation null of Appendix D.4 (polaudit.shuffling_robustness, unchanged), per characteristic.
compute_null() also bootstraps the D-vs-N gap, which needs a dataset with both a demographic and a non-demographic characteristic; here every
characteristic is its own cleaned dataset (ratings of excluded categories removed for that characteristic only), so that gap cannot be formed and
the per-characteristic part of compute_null is repeated here with the same functions."""
import sys, time, threading
sys.dont_write_bytecode = True
sys.path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parent))
from common import *                                                   # noqa: E402,F403
from polaudit.pipeline import run_dataset                              # noqa: E402
from polaudit.attribution_bootstrap import attribution_table           # noqa: E402
from polaudit.shuffling_robustness import _null_one, _poisson_binomial # noqa: E402

df = load_long()
pd.set_option("display.width", 220)
rows, trig = [], []
def work(box):
    s = time.time()
    for c in MAPPINGS:
        res = run_dataset(make_spec(c, df), raw=df)
        t1 = time.time()
        table = attribution_table(res, DEMOGRAPHIC)
        rws = res.pruned[c].result.set_index("item_id")
        testable = (rws["polarised"] & (rws["kept_groups"].map(len) >= res.tool.min_groups)).reindex(table.index, fill_value=False)
        items = table.index[testable.to_numpy()]
        null = _null_one(res, c, items, exclude_observed=False)           # observed assignment included
        n, observed = len(items), int(null["observed"].sum())
        pmf = _poisson_binomial(null["chance_probability"]); cdf = np.cumsum(pmf)
        mean = 100 * float(null["chance_probability"].sum()) / n
        low, high = (100 * int(np.searchsorted(cdf, x)) / n for x in (0.025, 0.975))
        rows.append(dict(characteristic=c, n_groups=len(res.pruned[c].counts), testable=n, observed_attributed=observed, observed_pct=round(100 * observed / n, 2),
                         chance_mean_pct=round(mean, 2), chance_ci_low_pct=round(low, 2), chance_ci_high_pct=round(high, 2),
                         excess_pct=round(100 * observed / n - mean, 2), ratio=round(100 * observed / n / mean, 3) if mean > 0 else np.nan,
                         p=float(min(1.0, pmf[observed:].sum())), max_assignments_log10=round(float(null["assignments_log10"].max()), 1),
                         brute_force_cases_checked=null["brute_checked"], seconds_permutation_only=round(time.time() - t1, 1)))
        trig.append(pd.DataFrame({"characteristic": c, "item_id": items, "chance_probability": null["chance_probability"], "observed_attributed": null["observed"]}))
        print(f"[{c}: {n} testable, {observed} observed, {time.time()-t1:.0f}s permutation]", flush=True)
    box["done"] = time.time() - s
box = {}
th = threading.Thread(target=work, args=(box,), daemon=True); th.start(); th.join(1500)       # includes the AU analysis (~90 s each) before the 10-minute count
out = pd.DataFrame(rows)
if rows: out.to_csv(OUT / "table5_permutation_per_characteristic.csv", index=False)
if trig: pd.concat(trig).to_csv(OUT / "table5_permutation_per_trigger.csv", index=False)
print(out.to_string(index=False)); print("finished:", "done" in box)
