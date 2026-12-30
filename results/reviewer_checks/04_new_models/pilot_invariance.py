"""Step 2 pilot of the invariance (persona) prompt: the first 20 POPQUORN (text, characteristic) rows, one call each, per new model.
Run from the repository root:  py new_results/reviewer_checks/04_new_models/pilot_invariance.py"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import pandas as pd

from polaudit.persona_annotation import annotate_personas, persona_long
from new_models_lib import CONFIGS, HERE, build_model, save_settings, saved_persona_inputs, scd_prompt

OUT = HERE / "pilot"
inputs = saved_persona_inputs()
print("persona rows equal the saved runs (ids, characteristics, groups, order):", {d: len(t) for d, t in inputs.items()})
pq = {"popquorn": inputs["popquorn"].head(20)}
summary = []
for name in CONFIGS:
    model, prov, log = build_model(name, OUT / f"invariance_{name}", limit=40)
    err = ""
    try:
        annotate_personas(model, pq, OUT / f"invariance_{name}", prompt=scd_prompt, run="pilot_scd", seed=42, first_max_tokens=model.config.max_tokens, show_progress=False)
    except Exception as exc:
        err = log.scrub(f"{type(exc).__name__}: {exc}")[:300]
    save_settings(OUT / f"invariance_{name}", name, prov)
    calls = [json.loads(l) for l in (OUT / f"invariance_{name}" / f"{name}_calls.jsonl").read_text(encoding="utf-8").splitlines()]
    ok = [c for c in calls if c["status"] == "ok"]
    csv = OUT / f"invariance_{name}" / "popquorn" / "pilot_scd" / f"{name}.csv"
    long = persona_long(pd.read_csv(csv, dtype={"item_id": str})) if csv.exists() else pd.DataFrame(columns=["label"])
    rows_done = long[["item_id", "dimension"]].drop_duplicates().shape[0] if len(long) else 0
    trunc = [c for c in ok if str(c.get("finish_reason", "")).lower() in ("length", "finish_reason.max_tokens", "max_tokens")]
    refus = [c for c in ok if c.get("refusal") or c.get("block_reason") or "content_filter" in str(c.get("finish_reason", "")).lower() or "safety" in str(c.get("finish_reason", "")).lower() or not c.get("reply")]
    summary.append({"model": name, "api_calls_total": len(calls), "failed_calls": len(calls) - len(ok), "rows_labelled": rows_done, "of": 20, "calls_per_row": round(len(ok) / 20, 2),
                    "share_rows_parsed": rows_done / 20, "calls_truncated": len(trunc), "refusals_or_empty": len(refus), "groups_rated": len(long),
                    "share_toxic": round(float((long["label"] == "toxic").mean()), 3) if len(long) else None,
                    "prompt_tokens": sum(c["prompt_tokens"] or 0 for c in ok), "completion_tokens": sum(c["completion_tokens"] or 0 for c in ok),
                    "reasoning_tokens": sum(c.get("reasoning_tokens") or 0 for c in ok), "accepted_settings": json.dumps(prov.settings()), "error": err})
s = pd.DataFrame(summary)
s.to_csv(OUT / "pilot_invariance_summary.csv", index=False)
print(s.T.to_string())
