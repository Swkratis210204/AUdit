"""Split-half replication of the default-prompt alignments. Saved results only, no API call.

Run from the repository root:  py new_results/reviewer_checks/02_split_half_replication/split_half_replication.py     (after 01_baseline_reproduction/reproduce_baseline.py)

Design
- Split by TEXT (item_id): the distinct texts of a dataset are shuffled and cut into two halves of equal size (an odd text is left out of that split), so a text never appears in both
  halves. Both rows of a text (one per characteristic) go to the same half. Kumar: the 340 distinct texts of the 342-row sample that was queried.
- 1,000 random splits, numpy default_rng(SPLIT_SEED).
- In each half the kappa of every model x group cell is recomputed on that half's polarizer rows (point estimate, same kappa as the paper).
- Secondary: for the paper's supported cells only, 200 bootstrap resamples of the half's polarizer rows of the characteristic (default_rng(BOOT_SEED)); a cell is 'supported
  again' when the 2.5th to 97.5th percentile range excludes 0.
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import rankdata

here = Path(__file__).resolve().parent
sys.path.insert(0, str(here.parent))
OUT = here / "results"
from checks_common import KEYS, MODELS, _interval, _kappa, load_blocks, paper_cells, supported   # noqa: E402

SPLITS, SPLIT_SEED = 1_000, 42
BOOT_REPS, BOOT_SEED = 200, 43
SMALL = 5

blocks, cover = load_blocks()
paper = paper_cells(blocks)
paper_idx = paper.set_index(KEYS)

# ---- splits: code[s, t] = 0 (half A), 1 (half B) or -1 (left out) for the t-th distinct text of the dataset
codes = {}
for name, dims in blocks.items():
    texts = sorted({i for b in dims.values() for i in b["item_ids"]})
    n_t = len(texts)
    half = n_t // 2
    rng = np.random.default_rng(SPLIT_SEED)
    code = np.full((SPLITS, n_t), -1, dtype=np.int8)
    for s in range(SPLITS):
        perm = rng.permutation(n_t)
        code[s, perm[:half]], code[s, perm[half:2 * half]] = 0, 1
    codes[name] = (texts, code, half)
    print(f"{name}: {n_t} distinct texts, halves of {half}" + (" (one text left out per split)" if n_t % 2 else ""), flush=True)

# ---- cells: kappa in half A and half B for every split
cell_rows, K = [], {}
for name, dims in blocks.items():
    texts, code, half = codes[name]
    pos = {t: i for i, t in enumerate(texts)}
    for dim, b in dims.items():
        row_code = code[:, [pos[i] for i in b["item_ids"]]]                  # splits x rows
        for j, g in enumerate(b["groups"]):
            present, position = b["present"][:, j], b["position"][:, j]
            wa, wb = (row_code == 0) * present[None, :], (row_code == 1) * present[None, :]
            na, nb = wa.sum(1), wb.sum(1)
            for m in MODELS:
                label = b["label"][m]
                ka, kb = _kappa(wa.astype(float), position, label), _kappa(wb.astype(float), position, label)
                key = (name, m, dim, g)
                K[key] = (ka, kb, na, nb)
                p = paper_idx.loc[key]
                ok = np.isfinite(ka) & np.isfinite(kb)
                small_any = (na < SMALL) | (nb < SMALL)
                cell_rows.append({
                    "dataset": name, "model": m, "characteristic": dim, "group": g, "n_texts_full": int(p["n_texts"]), "kappa_full": p["kappa"],
                    "ci_low_full": p["ci_low"], "ci_high_full": p["ci_high"], "supported_full": bool(p["supported"]),
                    "mean_n_half": round(float(np.mean(np.r_[na, nb])), 2), "min_n_half": int(min(na.min(), nb.min())),
                    "share_splits_a_half_lt5": round(float(small_any.mean()), 4), "flag_half_lt5": bool(small_any.any()),
                    "splits_defined": int(ok.sum()),
                    "mean_kappa_A": round(float(np.nanmean(ka)), 4) if np.isfinite(ka).any() else np.nan,
                    "mean_kappa_B": round(float(np.nanmean(kb)), 4) if np.isfinite(kb).any() else np.nan,
                    "share_same_sign": round(float((np.sign(ka[ok]) == np.sign(kb[ok])).mean()), 4) if ok.any() else np.nan,
                    "share_above_zero_both": round(float(((ka[ok] > 0) & (kb[ok] > 0)).mean()), 4) if ok.any() else np.nan,
                    "share_below_zero_both": round(float(((ka[ok] < 0) & (kb[ok] < 0)).mean()), 4) if ok.any() else np.nan,
                    "share_same_sign_as_full": round(float(np.mean(np.r_[np.sign(ka[np.isfinite(ka)]) == np.sign(p["kappa"]), np.sign(kb[np.isfinite(kb)]) == np.sign(p["kappa"])])), 4)})
cells = pd.DataFrame(cell_rows)
cells.to_csv(OUT / "kappa_halves_per_cell.csv", index=False)

# ---- 1. correlation between the kappas of the two halves, over all cells of a dataset, per split, averaged over the splits
corr_rows = []
for name in blocks:
    keys = [k for k in K if k[0] == name]
    KA, KB = np.column_stack([K[k][0] for k in keys]), np.column_stack([K[k][1] for k in keys])
    pear, spear = [], []
    for s in range(SPLITS):
        ok = np.isfinite(KA[s]) & np.isfinite(KB[s])
        if ok.sum() < 3 or np.std(KA[s][ok]) == 0 or np.std(KB[s][ok]) == 0:
            continue
        pear.append(np.corrcoef(KA[s][ok], KB[s][ok])[0, 1])
        spear.append(np.corrcoef(rankdata(KA[s][ok]), rankdata(KB[s][ok]))[0, 1])
    corr_rows.append({"dataset": name, "cells": len(keys), "splits_with_a_correlation": len(pear), "mean_pearson": round(float(np.mean(pear)), 4),
                      "sd_pearson_over_splits": round(float(np.std(pear, ddof=1)), 4), "pearson_p2.5": round(float(np.percentile(pear, 2.5)), 4),
                      "pearson_p97.5": round(float(np.percentile(pear, 97.5)), 4), "mean_spearman": round(float(np.mean(spear)), 4)})
pd.DataFrame(corr_rows).to_csv(OUT / "half_correlation_by_dataset.csv", index=False)

# ---- 2 and 3. sign agreement of the supported cells and of the others
def agg(part):
    return pd.Series({"cells": len(part), "mean_share_same_sign": part["share_same_sign"].mean(), "min_share_same_sign": part["share_same_sign"].min(),
                      "mean_share_above_zero_both": part["share_above_zero_both"].mean(), "mean_share_below_zero_both": part["share_below_zero_both"].mean(),
                      "mean_kappa_A": part["mean_kappa_A"].mean(), "mean_kappa_B": part["mean_kappa_B"].mean(),
                      "cells_flagged_half_lt5": int(part["flag_half_lt5"].sum())})
cells["cell_type"] = np.where(cells["supported_full"], "supported (paper)", "not supported (paper)")
by_type = cells.groupby(["dataset", "cell_type"]).apply(agg).round(4).reset_index()
tot = cells.groupby("cell_type").apply(agg).round(4).reset_index().assign(dataset="all datasets")
pd.concat([by_type, tot], ignore_index=True).to_csv(OUT / "sign_agreement_supported_vs_not.csv", index=False)

# ---- secondary: supported cells, bootstrap inside each half
rng = np.random.default_rng(BOOT_SEED)
sup = cells[cells["supported_full"]]
boot = {tuple(r[k] for k in KEYS): {"half_supported": 0, "half_defined": 0, "both_supported": 0, "half_supported_same_sign": 0} for _, r in sup.iterrows()}
sup_by_block = {}
for _, r in sup.iterrows():
    sup_by_block.setdefault((r["dataset"], r["characteristic"]), []).append((r["model"], r["group"]))
for (name, dim), members in sup_by_block.items():
    texts, code, _ = codes[name]
    pos = {t: i for i, t in enumerate(texts)}
    b = blocks[name][dim]
    row_code = code[:, [pos[i] for i in b["item_ids"]]]
    for s in range(SPLITS):
        both = {mg: 0 for mg in members}
        for h in (0, 1):
            idx = np.where(row_code[s] == h)[0]
            if len(idx) == 0:
                continue
            counts = rng.multinomial(len(idx), np.full(len(idx), 1.0 / len(idx)), size=BOOT_REPS).astype(float)
            for m, g in members:
                j = b["groups"].index(g)
                present = b["present"][idx, j]
                values = _kappa(counts * present[None, :], b["position"][idx, j], b["label"][m][idx])
                low, high, _ = _interval(values)
                key = (name, m, dim, g)
                if np.isfinite(low):
                    boot[key]["half_defined"] += 1
                    if supported(round(low, 4), round(high, 4)):
                        boot[key]["half_supported"] += 1
                        both[(m, g)] += 1
                        if np.sign(low) == np.sign(paper_idx.loc[key, "kappa"]):
                            boot[key]["half_supported_same_sign"] += 1
        for m, g in members:
            if both[(m, g)] == 2:
                boot[(name, m, dim, g)]["both_supported"] += 1
brows = []
for key, v in boot.items():
    p = paper_idx.loc[key]
    brows.append({"dataset": key[0], "model": key[1], "characteristic": key[2], "group": key[3], "kappa_full": p["kappa"], "ci_low_full": p["ci_low"], "ci_high_full": p["ci_high"],
                  "n_texts_full": int(p["n_texts"]), "mean_n_half": float(cells.set_index(KEYS).loc[key, "mean_n_half"]),
                  "share_halves_supported_again": round(v["half_supported"] / (2 * SPLITS), 4), "share_halves_with_a_range": round(v["half_defined"] / (2 * SPLITS), 4),
                  "share_halves_supported_same_sign_as_full": round(v["half_supported_same_sign"] / (2 * SPLITS), 4),
                  "share_splits_supported_in_both_halves": round(v["both_supported"] / SPLITS, 4)})
bt = pd.DataFrame(brows)
bt.to_csv(OUT / "supported_again_per_cell.csv", index=False)
bt.groupby("dataset")[["share_halves_supported_again", "share_halves_supported_same_sign_as_full", "share_splits_supported_in_both_halves"]].mean().round(4).reset_index().to_csv(
    OUT / "supported_again_by_dataset.csv", index=False)

pd.DataFrame([{"splits": SPLITS, "split_seed": SPLIT_SEED, "bootstrap_resamples_per_half": BOOT_REPS, "bootstrap_seed": BOOT_SEED, "small_half_flag": SMALL}]).to_csv(OUT / "settings.csv", index=False)
print(pd.DataFrame(corr_rows).to_string(index=False))
print(pd.concat([by_type, tot], ignore_index=True).to_string(index=False))
print(bt.groupby("dataset")[["share_halves_supported_again", "share_splits_supported_in_both_halves"]].mean().round(3))
