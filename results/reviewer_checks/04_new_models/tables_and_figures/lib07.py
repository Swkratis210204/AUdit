"""Shared code of 04_new_models/tables_and_figures. Saved labels only: no API call, no network, no environment variable is read.

Nothing of the paper's code is rewritten. The numbers come from polaudit's own functions (`_block`, `_tables_of_block`, `compare_models`), the tables from
paper/scripts/make_tables.py (`kappa_default_pivot`, `kappa_tables`) and the figure from paper/model_comparison.py (`model_comparison_figure`); only the list of
models and the folder they read from are changed (by assignment inside this process, no existing file is touched).
"""
import ast
import importlib.util
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
RESULTS = ROOT / "new_results"
NEW_LABELS = RESULTS / "reviewer_checks" / "04_new_models" / "labels"
sys.path.insert(0, str(ROOT / "polaudit" / "src"))
sys.path.insert(0, str(ROOT))
from polaudit.datasets import SPECS                                                              # noqa: E402
from polaudit.kappa_groups import MODELS, _block, _model_labels, _tables_of_block                # noqa: E402
from polaudit.names import DATASET_ORDER                                                         # noqa: E402
from polaudit.persona_annotation import collect_persona_runs                                     # noqa: E402

OLD = list(MODELS)                                  # chatgpt, deepseek, gemini, mistral
NEW = ["gpt54mini", "gemini35lite"]
SIX = OLD + NEW
SHORT = {"gpt54mini": "GPT-5.4", "gemini35lite": "Gem-3.5"}
REPS, SEED = 1_000, 42
INPUTS = HERE / "inputs"
OUT = HERE / "results"


def load_make_tables():
    """paper/scripts/make_tables.py, imported as it is (it has no package)."""
    spec = importlib.util.spec_from_file_location("make_tables", ROOT / "paper" / "scripts" / "make_tables.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def polarizer_rows():
    """{dataset: DataFrame(dimension, item_id, group_label)} at the minimum of 10 polarizers per group, restricted to the rows given to the models
    (aposteriori_for_models.csv: for Kumar the 342-row sample), as polaudit's compute_kappa does."""
    pol = pd.read_csv(RESULTS / "min_threshold" / "polarizers.csv", dtype={"item_id": str})
    pol = pol[pol["minimum"] == 10].copy()
    pol["group_label"] = pol["group_label"].map(ast.literal_eval)
    given = pd.read_csv(RESULTS / "aposteriori_for_models.csv", dtype={"item_id": str})
    out = {}
    for name in DATASET_ORDER:
        part = given[given["dataset"] == name]
        keys = set(zip(part["dimension"], part["item_id"].astype(str)))
        rows = pol[pol["dataset"] == name][["dimension", "item_id", "group_label"]]
        rows = rows[[k in keys for k in zip(rows["dimension"], rows["item_id"])]]
        out[name] = rows.sort_values(["dimension", "item_id"], kind="stable").reset_index(drop=True)
    return out


def six_model_labels(name, scd_old, scd_new):
    """The saved ratings of the six models of one dataset, in the layout of polaudit's `_model_labels`."""
    old = _model_labels(RESULTS, name, OLD, scd_old, need_scd=True)
    new = _model_labels(NEW_LABELS, name, NEW, scd_new, need_scd=True)
    return {"baseline": {**old["baseline"], **new["baseline"]}, "scd": {**old["scd"], **new["scd"]}}


def kappa_all():
    """polaudit's by_group table (both prompts, six models) with the paper's settings: 1,000 resamples of the polarizers of a characteristic, seed 42,
    a rating of 3 or more is toxic."""
    rows = polarizer_rows()
    scd_old, scd_new = collect_persona_runs(RESULTS, "scd"), collect_persona_runs(NEW_LABELS, "scd")
    by_group, gaps = [], []
    for name in DATASET_ORDER:
        labels = six_model_labels(name, scd_old, scd_new)
        for dim in SPECS[name].dimensions:
            if dim not in set(rows[name]["dimension"]):
                continue
            block = _block(rows[name], dim, labels, SIX, name)
            g, _, _ = _tables_of_block(name, dim, block, SIX, REPS, SEED)[0:3]
            by_group.extend(g)
    return pd.DataFrame(by_group)
