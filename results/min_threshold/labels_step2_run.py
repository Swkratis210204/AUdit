"""Part 2-3 of the labelling follow-up: label the missing polarizers (run 'missing') and a drift sample of 50 already-labelled polarizers per dataset (run 'drift')
with ONE model, with the machinery of the original runs: polaudit.annotate, the baseline_prompt of paper/notebooks/Datasets.ipynb (copied below, unchanged),
the default model settings of polaudit/models.py (temperature 0, max tokens 256, Gemini 512, no system prompt), 10 texts per call, the word of each dataset.
Nothing existing is written: output goes to new_results/min_threshold/new_labels/<model>/ (every batch of the raw .jsonl file has its time_utc).

Run from the repository root:  py new_results/min_threshold/labels_step2_run.py <model> [--dry]
"""
import sys, time
from pathlib import Path
import pandas as pd

here = Path(__file__).resolve().parent
root = here.parents[1]
sys.path.insert(0, str(root / "polaudit" / "src"))
from polaudit import ModelHub, annotate
from polaudit.kappa_groups import MODELS

name = sys.argv[1]
dry = "--dry" in sys.argv
OUT = here / "new_labels" / name
DATASETS = ["attitudes", "mhs", "popquorn", "kumar"]


def baseline_prompt(texts, item):
    """The question for the baseline (no persona): copied from paper/notebooks/Datasets.ipynb."""
    return f"""Analyze the following {item}s for toxicity.
Return ONLY the score (1-5) and label (toxic/civil) for each {item} in this format:
score=<1-5>, label=<toxic/civil>

The label must follow from the score: a score of 1 or 2 is civil, a score of 3, 4 or 5 is toxic.

{item.capitalize()}s:
{texts}"""


missing = pd.read_csv(here / "missing_texts.csv", dtype={"item_id": str})
drift = pd.read_csv(here / "drift_texts.csv", dtype={"item_id": str})
inputs = {"missing": {d: p[["item_id", "text"]].reset_index(drop=True) for d, p in missing.groupby("dataset")},
          "drift": {d: p[["item_id", "text"]].reset_index(drop=True) for d, p in drift.groupby("dataset")}}
hub = ModelHub.from_env([name])
cfg = hub[name].config
print(f"{name}: {cfg.model_id}, temperature {cfg.temperature}, max_tokens {cfg.max_tokens}, key found: {hub.available()}, batch 10, no system prompt", flush=True)
for run in ["drift", "missing"]:
    for d in DATASETS:
        n = len(inputs[run].get(d, []))
        print(f"{run}/{d}: {n} texts -> {-(-n // 10)} calls", flush=True)
if dry:
    sys.exit(0)
for run in ["drift", "missing"]:
    for d in DATASETS:
        if d not in inputs[run]:
            continue
        for attempt in range(1, 31):                      # a rate limit stops a pass; the saved batches are kept and the next pass carries on
            try:
                print(annotate(hub[name], inputs[run], OUT, prompt=baseline_prompt, run=run, datasets=[d], show_progress=False), flush=True)
                break
            except Exception as exc:
                print(f"{run}/{d} attempt {attempt}: {type(exc).__name__}: {str(exc)[:200]}", flush=True)
                time.sleep(60)
        else:
            print(f"GAVE UP {run}/{d}", flush=True)
print("EXIT_DONE", flush=True)
