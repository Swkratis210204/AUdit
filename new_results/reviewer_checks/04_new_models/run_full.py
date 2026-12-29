"""Step 3: label the paper's polarizer texts with a new model, default prompt and then the invariance (persona) prompt, all four datasets.
Run from the repository root, one process per model (they can run side by side):
    py new_results/reviewer_checks/04_new_models/run_full.py gpt54mini
    py new_results/reviewer_checks/04_new_models/run_full.py gemini35lite
    add --dry to check everything without any API call.
Output (nothing existing is touched): labels/<dataset>/baseline/<model>.csv (+ raw/) for the default prompt, labels/<dataset>/scd/<model>.csv (+ raw/) for the persona prompt,
labels/<model>_calls.jsonl (one line per API call: finish reason, tokens, errors, reply; no key), labels/run_log.csv, labels/settings.json.
A stopped run resumes at the first missing batch / row when started again. Stops when the model's call count would exceed CALL_LIMIT (1.5 x the 746 estimated calls)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from polaudit.annotation import annotate
from polaudit.persona_annotation import annotate_personas
from new_models_lib import CONFIGS, DATASETS, HERE, RESULTS, baseline_prompt, build_model, save_settings, saved_inputs, saved_persona_inputs, scd_prompt
from polaudit.env import Env

OUT = HERE / "labels"
ESTIMATE = {"baseline": 65, "scd": 681}                # calls per model: 5+16+10+34 batches, 51+183+105+342 rows
CALL_LIMIT = int(1.5 * sum(ESTIMATE.values()))          # 1,119 per model, 2,238 for the two models

if __name__ == "__main__":
    name = sys.argv[1]
    dry = "--dry" in sys.argv
    assert name in CONFIGS, f"unknown model {name}; known: {list(CONFIGS)}"
    base_inputs, scd_inputs = saved_inputs("baseline"), saved_persona_inputs()          # both stop when the ids differ from the saved runs
    cfg = CONFIGS[name]
    key_ok = Env.load().has(cfg.api_key_env)
    print(f"{name}: {cfg.model_id}, key found: {key_ok}, call limit {CALL_LIMIT}")
    for d in DATASETS:
        n_b, n_s = len(base_inputs[d]), len(scd_inputs[d])
        print(f"  {d}: default prompt {n_b} texts -> {-(-n_b // 10)} calls | persona prompt {n_s} rows -> {n_s} calls | -> {OUT / d}")
    if dry:
        sys.exit(0)
    assert key_ok, "no API key found for this model"
    model, prov, log = build_model(name, OUT, limit=CALL_LIMIT)
    try:
        for prompt_name in ("baseline", "scd"):
            for d in DATASETS:
                log.context = {"dataset": d, "prompt": prompt_name}
                if prompt_name == "baseline":
                    annotate(model, base_inputs, OUT, prompt=baseline_prompt, run="baseline", batch_size=10, parse_retries=2, datasets=[d], show_progress=False)
                else:
                    annotate_personas(model, scd_inputs, OUT, prompt=scd_prompt, run="scd", seed=42, max_attempts=3, first_max_tokens=cfg.max_tokens, datasets=[d], show_progress=False)
                print(f"done {name} {prompt_name} {d}; API calls so far: {log.n}", flush=True)
                save_settings(OUT, name, prov)
        print("ALL DONE", log.n, "calls", flush=True)
    except Exception as exc:
        save_settings(OUT, name, prov)
        print("STOPPED:", log.scrub(f"{type(exc).__name__}: {exc}")[:300], "| calls so far:", log.n, "| start the same command again to resume", flush=True)
        sys.exit(1)
