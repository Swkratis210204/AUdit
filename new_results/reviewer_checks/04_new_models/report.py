"""Final report of the new-model labelling (no API call): texts and calls, parse failures, truncation, refusals, share toxic next to the four original models.
Run: py new_results/reviewer_checks/04_new_models/report.py      Writes results tables to report/ and report/report.md"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import pandas as pd

from polaudit.persona_annotation import persona_long
from new_models_lib import CONFIGS, DATASETS, HERE, ORIGINAL, RESULTS

LAB, OUT = HERE / "labels", HERE / "report"
OUT.mkdir(exist_ok=True)
NEW, RUNS = list(CONFIGS), {"default": "baseline", "persona (invariance)": "scd"}


def toxic_share(csv, persona):
    if not csv.exists():
        return None, 0
    t = pd.read_csv(csv, dtype={"item_id": str})
    if persona:
        t = persona_long(t)
        return float((t["label"] == "toxic").mean()), len(t)
    return float((t["label"] == "toxic").mean()), len(t)


rows, calls = [], []
for prompt, run in RUNS.items():
    for d in DATASETS:
        for m in NEW + ORIGINAL:
            folder = (LAB if m in NEW else RESULTS) / d / run
            share, n = toxic_share(folder / f"{m}.csv", run == "scd")
            raw = folder / "raw" / f"{m}.raw.jsonl"
            recs = [json.loads(l) for l in raw.read_text(encoding="utf-8").splitlines()] if raw.exists() else []
            rows.append({"prompt": prompt, "dataset": d, "model": m, "kind": "new" if m in NEW else "original", "units": len(recs) and sum(r["status"] == "ok" for r in recs),
                         "labels_or_group_ratings": n, "share_toxic": round(share, 3) if share is not None else None,
                         "asked_again": sum(1 for r in recs if r["status"] == "ok" and r["attempts"] > 1), "never_parsed": sum(1 for r in recs if r["status"] != "ok")})
res = pd.DataFrame(rows)
res.to_csv(OUT / "toxic_share_and_parsing.csv", index=False)
for m in NEW:
    f = LAB / f"{m}_calls.jsonl"
    if not f.exists():
        continue
    for l in f.read_text(encoding="utf-8").splitlines():
        c = json.loads(l)
        fr = str(c.get("finish_reason", "")).lower()
        calls.append({"model": m, "dataset": c.get("dataset"), "prompt": c.get("prompt"), "status": c["status"],
                      "truncated": c["status"] == "ok" and fr in ("length", "finish_reason.max_tokens", "max_tokens"),
                      "refusal_or_empty": c["status"] == "ok" and bool(c.get("refusal") or c.get("block_reason") or "content_filter" in fr or "safety" in fr or not c.get("reply")),
                      "prompt_tokens": c.get("prompt_tokens") or 0, "completion_tokens": c.get("completion_tokens") or 0, "reasoning_tokens": c.get("reasoning_tokens") or 0})
cl = pd.DataFrame(calls)
if len(cl):
    agg = cl.groupby(["model", "prompt", "dataset"]).agg(api_calls=("status", "size"), failed_calls=("status", lambda s: int((s != "ok").sum())), truncated=("truncated", "sum"),
                                                         refusal_or_empty=("refusal_or_empty", "sum"), prompt_tokens=("prompt_tokens", "sum"), completion_tokens=("completion_tokens", "sum"),
                                                         reasoning_tokens=("reasoning_tokens", "sum")).reset_index()
    agg.to_csv(OUT / "calls_by_model_prompt_dataset.csv", index=False)
    print(agg.to_string(index=False))
wide = res.pivot_table(index=["prompt", "dataset"], columns="model", values="share_toxic").reset_index()
wide.to_csv(OUT / "share_toxic_wide.csv", index=False)
print(wide.round(3).to_string(index=False))
new = res[res.kind == "new"]
print(new[["prompt", "dataset", "model", "units", "labels_or_group_ratings", "asked_again", "never_parsed"]].to_string(index=False))
settings = (LAB / "settings.json").read_text(encoding="utf-8") if (LAB / "settings.json").exists() else "{}"
(OUT / "report.md").write_text("# New-model labelling: report\n\nTables: toxic_share_and_parsing.csv, share_toxic_wide.csv, calls_by_model_prompt_dataset.csv. Accepted settings:\n\n```\n" + settings + "\n```\n", encoding="utf-8")
