"""Step 2 pilot: 20 POPQUORN texts (the first 20 of the saved default-prompt set, two calls of ten) per new model, default prompt.
Run from the repository root:  py new_results/reviewer_checks/04_new_models/pilot.py"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import pandas as pd

from new_models_lib import CONFIGS, HERE, baseline_prompt, build_model, save_settings, saved_inputs

OUT = HERE / "pilot"
inputs = saved_inputs("baseline")
pq = {"popquorn": inputs["popquorn"].head(20)}
summary = []
for name in CONFIGS:
    model, prov, log = build_model(name, OUT, limit=12)           # at most 12 API calls per model in the pilot (2 needed + parameter probing)
    err = ""
    try:
        annotate_out = __import__("polaudit.annotation", fromlist=["annotate"]).annotate(model, pq, OUT, prompt=baseline_prompt, run="pilot_default", batch_size=10, show_progress=False)
    except Exception as exc:
        err = log.scrub(f"{type(exc).__name__}: {exc}")[:300]
    save_settings(OUT, name, prov)
    calls = [json.loads(l) for l in (OUT / f"{name}_calls.jsonl").read_text(encoding="utf-8").splitlines()]
    ok = [c for c in calls if c["status"] == "ok"]
    lab = OUT / "popquorn" / "pilot_default" / f"{name}.csv"
    table = pd.read_csv(lab) if lab.exists() else pd.DataFrame(columns=["label"])
    trunc = [c for c in ok if str(c.get("finish_reason", "")).lower() in ("length", "finish_reason.max_tokens", "max_tokens")]
    refus = [c for c in ok if c.get("refusal") or c.get("block_reason") or "content_filter" in str(c.get("finish_reason", "")).lower() or "safety" in str(c.get("finish_reason", "")).lower() or not c.get("reply")]
    summary.append({"model": name, "api_calls_total": len(calls), "failed_calls": len(calls) - len(ok), "ok_calls": len(ok), "texts_labelled": len(table), "of": 20,
                    "share_of_texts_parsed": len(table) / 20, "calls_truncated": len(trunc), "refusals_or_empty": len(refus),
                    "share_toxic": round(float((table["label"] == "toxic").mean()), 3) if len(table) else None,
                    "prompt_tokens": sum(c["prompt_tokens"] or 0 for c in ok), "completion_tokens": sum(c["completion_tokens"] or 0 for c in ok),
                    "reasoning_tokens": sum(c.get("reasoning_tokens") or 0 for c in ok), "accepted_settings": json.dumps(prov.settings()), "error": err})
s = pd.DataFrame(summary)
s.to_csv(OUT / "pilot_summary.csv", index=False)
print(s.T.to_string())
