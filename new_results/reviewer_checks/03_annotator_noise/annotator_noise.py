"""Annotator noise (POPQUORN and MHS, the two datasets with annotator ids). Saved results and the local raw files only, no API call.

Run from the repository root:  py new_results/reviewer_checks/03_annotator_noise/annotator_noise.py     (after 01_baseline_reproduction/reproduce_baseline.py)

Inputs: datasets/popquorn/popquorn.csv (user_id), datasets/mhs/train.parquet (annotator_id), the polarizers and group labels of the paper
(new_results/min_threshold/polarizers.csv, minimum 10), the saved default-prompt model labels (new_results/<dataset>/baseline/<model>.csv).

Part 1  Annotator bootstrap. The polarizer rows (text x characteristic) are fixed. In every replicate, the annotators of each group of a characteristic are drawn with replacement
    (as many as the group has), the group's label on each polarizer is recomputed from the drawn annotators' ratings (an annotator drawn twice counts twice;
    toxic = rating >= 3, majority, exact tie decided by the mean >= 3; a text on which no drawn annotator rated is skipped for that group in that replicate),
    and kappa is recomputed per model. 1,000 replicates, seed SEED_B1. All four models see the same replicates.
Part 2  Concentration. Per group: share of its ratings (on the polarizer texts) given by its top 1, 3 and 5 annotators. For the supported alignments: kappa recomputed with the
    top 1 and top 3 annotators of the group removed (labels recomputed from the remaining ratings; a text with no rating left is skipped) with the paper's text bootstrap
    (1,000 resamples of the polarizers, seed 42) to decide 'supported'.
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

here = Path(__file__).resolve().parent
sys.path.insert(0, str(here.parent))
OUT = here / "results"
from checks_common import KEYS, MODELS, REPS, SEED, SPECS, ROOT, THRESHOLD, _interval, _kappa, _r, load_blocks, paper_cells, supported   # noqa: E402

SEED_B1 = 42
DATASETS_B = ["popquorn", "mhs"]
TOP_K = (1, 3, 5)
MIN_R = 2     # a group takes part on a text only with at least 2 ratings on it (the paper's min_ratings=2; the baseline labels need this). Sensitivity with 1 (any rating) is reported too.

blocks, _ = load_blocks()
paper = paper_cells(blocks)
paper_idx = paper.set_index(KEYS)


def kappa_rows(present, position, label):
    """Cohen's kappa for every replicate; present and position are replicates x texts (position differs per replicate), label is (texts,). Same formula as polaudit _kappa."""
    tt, tc = (present * position * label).sum(1), (present * position * (1 - label)).sum(1)
    ct, cc = (present * (1 - position) * label).sum(1), (present * (1 - position) * (1 - label)).sum(1)
    total = tt + tc + ct + cc
    with np.errstate(divide="ignore", invalid="ignore"):
        model_rate, group_rate = (tt + ct) / total, (tt + tc) / total
        chance = model_rate * group_rate + (1 - model_rate) * (1 - group_rate)
        kappa = ((tt + cc) / total - chance) / (1 - chance)
    kappa = np.where((model_rate == 0) | (model_rate == 1), 0.0, kappa)
    return np.where(total > 0, kappa, np.nan)


def clean_with_annotators(name):
    """pipeline.clean (prefilter, map every dimension, drop ratings with a removed value in any dimension) but keeping the annotator column."""
    spec = SPECS[name]
    raw = spec.load(ROOT)
    table = spec.prefilter(raw) if spec.prefilter else raw
    out = table[["item_id", spec.annotator_column, "rating"]].rename(columns={spec.annotator_column: "annotator"}).copy()
    for dim, (column, mapping) in spec.dimensions.items():
        out[dim] = mapping(table[column]) if callable(mapping) else table[column].map(mapping)
    out = out.dropna(subset=list(spec.dimensions)).reset_index(drop=True)
    out["item_id"] = out["item_id"].astype(str)
    return out


def group_data(clean, name, dim, b):
    """For each group of a block: annotators (sorted ids) and dense annotator x text matrices of toxic / civil indicators, rating sums and rating counts."""
    pos = {t: i for i, t in enumerate(b["item_ids"])}
    sub = clean[clean["item_id"].isin(pos)]
    data = {}
    for g in b["groups"]:
        part = sub[sub[dim] == g]
        ann = sorted(part["annotator"].unique(), key=str)
        a_ix = {a: i for i, a in enumerate(ann)}
        T, C, S, N = (np.zeros((len(ann), b["n"])) for _ in range(4))
        for a, t, r in zip(part["annotator"], part["item_id"], part["rating"]):
            i, j = a_ix[a], pos[t]
            T[i, j] += r >= THRESHOLD
            C[i, j] += r < THRESHOLD
            S[i, j] += r
            N[i, j] += 1
        data[g] = {"annotators": ann, "T": T, "C": C, "S": S, "N": N}
    return data


def labels_from(W, d, min_r=MIN_R):
    """Group label of every text from annotator weights W (replicates x annotators): returns present, position (replicates x texts)."""
    tox, civ, tot, cnt = W @ d["T"], W @ d["C"], W @ d["S"], W @ d["N"]
    with np.errstate(divide="ignore", invalid="ignore"):
        by_mean = (tot / cnt >= THRESHOLD).astype(float)
    position = np.where(tox > civ, 1.0, np.where(tox < civ, 0.0, by_mean))
    return (cnt >= min_r).astype(float), position


rows_b1, rows_conc, rows_b2, rows_check = [], [], [], []
for name in DATASETS_B:
    clean = clean_with_annotators(name)
    ann_per_dim = {dim: clean.groupby("annotator")[dim].nunique().max() for dim in SPECS[name].dimensions}
    rng = np.random.default_rng(SEED_B1)
    for dim, b in blocks[name].items():
        gd = group_data(clean, name, dim, b)
        # ---- check: group labels recomputed from the raw ratings equal the saved labels
        mism = 0
        for j, g in enumerate(b["groups"]):
            d = gd[g]
            present, position = labels_from(np.ones((1, len(d["annotators"]))), d)
            mism += int((present[0] != b["present"][:, j]).sum() + ((position[0] != b["position"][:, j]) & (b["present"][:, j] == 1)).sum())
        rows_check.append({"dataset": name, "characteristic": dim, "polarizer_rows": b["n"], "label_mismatches": mism, "max_groups_per_annotator": int(ann_per_dim[dim])})
        n = b["n"]
        counts_text = np.random.default_rng(SEED).multinomial(n, np.full(n, 1.0 / n), size=REPS).astype(float)   # the paper's text resamples
        for j, g in enumerate(b["groups"]):
            d = gd[g]
            A = len(d["annotators"])
            ratings_per_ann = d["N"][:, b["present"][:, j] == 1].sum(1)
            order = np.argsort(-ratings_per_ann, kind="stable")
            total_ratings = ratings_per_ann.sum()
            conc = {f"share_top{k}": round(float(ratings_per_ann[order[:k]].sum() / total_ratings), 4) for k in TOP_K}
            rows_conc.append({"dataset": name, "characteristic": dim, "group": g, "annotators": A, "ratings_on_polarizers": int(total_ratings), "polarizer_texts": int(b["present"][:, j].sum()),
                              "max_ratings_one_annotator": int(ratings_per_ann.max()), **conc})
            # ---- B1: annotator bootstrap
            W = rng.multinomial(A, np.full(A, 1.0 / A), size=REPS).astype(float)
            present_b, position_b = labels_from(W, d)
            present_1, position_1 = labels_from(W, d, 1)
            # ---- B2: leave out the top annotators
            leave = {}
            for k in (1, 3):
                Wk = np.ones((1, A))
                Wk[0, order[:k]] = 0.0
                leave[k] = labels_from(Wk, d)
            for m in MODELS:
                label = b["label"][m]
                key = (name, m, dim, g)
                p = paper_idx.loc[key]
                vals = kappa_rows(present_b, position_b, label)
                low, high, undefined = _interval(vals)
                valid = vals[np.isfinite(vals)]
                vals1 = kappa_rows(present_1, position_1, label)
                low1, high1, _ = _interval(vals1)
                rows_b1.append({"annot_boot_low_any1": _r(low1), "annot_boot_high_any1": _r(high1), "supported_annot_boot_any1": supported(_r(low1), _r(high1)),
                                "dataset": name, "model": m, "characteristic": dim, "group": g, "n_texts": int(p["n_texts"]), "annotators": A, "kappa_full": p["kappa"],
                                "text_boot_low": p["ci_low"], "text_boot_high": p["ci_high"], "supported_text_boot": bool(p["supported"]),
                                "annot_boot_median": _r(np.median(valid)), "annot_boot_low": _r(low), "annot_boot_high": _r(high),
                                "supported_annot_boot": supported(_r(low), _r(high)), "replicates_without_kappa": undefined,
                                "share_replicates_kappa_gt0": round(float((valid > 0).mean()), 4), "mean_texts_compared": round(float(present_b.sum(1).mean()), 2),
                                "width_text_boot": _r(p["ci_high"] - p["ci_low"]), "width_annot_boot": _r(high - low)})
                if p["supported"]:
                    for k in (1, 3):
                        pres_k, pos_k = leave[k]
                        point = float(kappa_rows(pres_k, pos_k, label)[0])
                        # paper-style text bootstrap: resamples of the polarizers, weights = counts * (group still has a rating)
                        bv = np.array([np.nan])
                        pres_pos = pres_k[0]
                        n_k = int(pres_pos.sum())
                        bv = kappa_rows(counts_text * pres_pos[None, :], np.broadcast_to(pos_k[0], counts_text.shape), label)
                        lo, hi, _ = _interval(bv)
                        rows_b2.append({"dataset": name, "model": m, "characteristic": dim, "group": g, "left_out_top": k, "annotators_left_out": k,
                                        "ratings_removed_share": conc[f"share_top{k}"], "texts_left": n_k, "texts_full": int(p["n_texts"]),
                                        "kappa_full": p["kappa"], "ci_low_full": p["ci_low"], "ci_high_full": p["ci_high"],
                                        "kappa_left_out": _r(point), "ci_low_left_out": _r(lo), "ci_high_left_out": _r(hi),
                                        "same_sign": bool(np.sign(point) == np.sign(p["kappa"])), "above_zero": bool(point > 0), "supported_left_out": supported(_r(lo), _r(hi)),
                                        "labels_changed": int(((pos_k[0] != b["position"][:, j]) & (pres_pos == 1) & (b["present"][:, j] == 1)).sum() + int(((pres_pos == 0) & (b["present"][:, j] == 1)).sum()))})

check = pd.DataFrame(rows_check)
check.to_csv(OUT / "label_check.csv", index=False)
print(check.to_string(index=False))
assert check["label_mismatches"].sum() == 0, "group labels recomputed from the raw ratings differ from the saved ones, stopping"
b1, conc, b2 = pd.DataFrame(rows_b1), pd.DataFrame(rows_conc), pd.DataFrame(rows_b2)
b1.to_csv(OUT / "annotator_bootstrap_per_cell.csv", index=False)
conc.to_csv(OUT / "concentration_by_group.csv", index=False)
b2.to_csv(OUT / "leave_out_top_annotators.csv", index=False)
pd.DataFrame([{"annotator_bootstrap_replicates": REPS, "annotator_bootstrap_seed": SEED_B1, "text_bootstrap_resamples": REPS, "text_bootstrap_seed": SEED, "top_k_concentration": str(TOP_K), "leave_out": "1,3"}]).to_csv(OUT / "settings.csv", index=False)
print(b1[b1["supported_text_boot"]][["dataset", "model", "characteristic", "group", "kappa_full", "text_boot_low", "text_boot_high", "annot_boot_low", "annot_boot_high", "supported_annot_boot"]].to_string(index=False))
print(b1.groupby(["dataset", "supported_text_boot"])[["supported_annot_boot"]].agg(["sum", "count"]))
print(b2.to_string(index=False))
print(conc.to_string(index=False))
