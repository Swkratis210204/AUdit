"""Shared code of the reviewer checks (split-half replication, annotator noise). No API call, no environment variable is read.

Everything is read from saved results:
  new_results/min_threshold/polarizers.csv        the polarizers (text x characteristic) and each group's label, at the baseline minimum of 10
  new_results/<dataset>/baseline/<model>.csv      the saved default-prompt ratings of the four models
  new_results/aposteriori_for_models.csv          the rows that were given to the models (Kumar: the 342-row sample)
  new_results/kappa/default/kappa_by_group.csv    the paper's default-prompt kappas (only used to check the reproduction)
Kappa, the bootstrap (1,000 resamples of the polarizers of a characteristic, seed 42) and the 'supported' rule are those of polaudit/kappa_groups.py
(its _kappa and _interval are imported, not copied).
"""
import ast
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
RESULTS = ROOT / "new_results"
sys.path.insert(0, str(ROOT / "polaudit" / "src"))
from polaudit.datasets import SPECS                                                       # noqa: E402
from polaudit.kappa_groups import MODELS, THRESHOLD, _interval, _kappa, _model_labels, _r   # noqa: E402

DATASETS = ["attitudes", "popquorn", "mhs", "kumar"]
REPS, SEED = 1_000, 42
KEYS = ["dataset", "model", "characteristic", "group"]


def supported(low, high):
    """The paper's rule: the 95% range (as written in the csv, 4 decimals) lies strictly on one side of 0."""
    return bool(low > 0 or high < 0)


def load_blocks():
    """{dataset: {dimension: block}}. A block holds the usable polarizer rows of one characteristic and the arrays needed for kappa:
    rows (item_id, group_label), groups, present (n x G), position (n x G, 1 = toxic) and label[model] (n, 1 = the model rated the text >= 3).
    A row is usable when all four models rated the text (as in the paper); Kumar: only the rows given to the models (the 342-row sample)."""
    pol = pd.read_csv(RESULTS / "min_threshold" / "polarizers.csv", dtype={"item_id": str})
    pol = pol[pol["minimum"] == 10].copy()
    pol["group_label"] = pol["group_label"].map(ast.literal_eval)
    given = pd.read_csv(RESULTS / "aposteriori_for_models.csv", dtype={"item_id": str})
    blocks, report = {}, []
    for name in DATASETS:
        labels = _model_labels(RESULTS, name, MODELS, pd.DataFrame(), need_scd=False)
        base_items = set.intersection(*(set(labels["baseline"][m].index) for m in MODELS))
        keys = set(zip(given.loc[given["dataset"] == name, "dimension"], given.loc[given["dataset"] == name, "item_id"]))
        rows_all = pol[pol["dataset"] == name].drop(columns=["dataset", "minimum"]).sort_values(["dimension", "item_id"], kind="stable").reset_index(drop=True)
        usable = np.array([(i in base_items) and (name != "kumar" or (d, i) in keys) for d, i in zip(rows_all["dimension"], rows_all["item_id"])])
        rows = rows_all[usable].reset_index(drop=True)
        report.append({"dataset": name, "polarizer_rows_at_min10": len(rows_all), "usable_rows": len(rows), "usable_distinct_texts": rows["item_id"].nunique()})
        blocks[name] = {}
        for dim in SPECS[name].dimensions:
            part = rows[rows["dimension"] == dim].reset_index(drop=True)
            if part.empty:
                continue
            gl = sorted({str(g) for lab in part["group_label"] for g in lab})
            n = len(part)
            present, position = np.zeros((n, len(gl))), np.zeros((n, len(gl)))
            for i, lab in enumerate(part["group_label"]):
                for g, v in lab.items():
                    present[i, gl.index(str(g))], position[i, gl.index(str(g))] = 1.0, 1.0 if v == "toxic" else 0.0
            blocks[name][dim] = {"rows": part, "n": n, "groups": gl, "present": present, "position": position,
                                 "item_ids": part["item_id"].to_numpy(),
                                 "label": {m: (labels["baseline"][m].loc[part["item_id"]].to_numpy() >= THRESHOLD).astype(float) for m in MODELS}}
    return blocks, pd.DataFrame(report)


def paper_cells(blocks, reps=REPS, seed=SEED):
    """The paper's default-prompt cells recomputed: kappa, 95% range, n_texts per dataset, model, characteristic and group (same resamples as the paper)."""
    out = []
    for name, dims in blocks.items():
        for dim, b in dims.items():
            n = b["n"]
            counts = np.random.default_rng(seed).multinomial(n, np.full(n, 1.0 / n), size=reps).astype(float)
            for j, g in enumerate(b["groups"]):
                present, position = b["present"][:, j], b["position"][:, j]
                for m in MODELS:
                    label = b["label"][m]
                    point = float(_kappa(present[None, :], position, label)[0])
                    low, high, _ = _interval(_kappa(counts * present[None, :], position, label))
                    out.append({"dataset": name, "model": m, "characteristic": dim, "group": g, "n_texts": int(present.sum()),
                                "kappa": _r(point), "ci_low": _r(low), "ci_high": _r(high)})
    cells = pd.DataFrame(out)
    cells["supported"] = [supported(l, h) for l, h in zip(cells["ci_low"], cells["ci_high"])]
    return cells
