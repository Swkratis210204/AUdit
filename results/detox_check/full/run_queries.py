"""Part 1 of the full Detox run: the four original models on the 195 distinct comments of the sample (default prompt: 170 new comments, the 25 pilot comments are reused;
prompt invariance: one call per sample row). polaudit.annotate / annotate_personas / ModelHub (DEFAULT_CONFIGS) are used unchanged; the prompts are the paper's baseline_prompt and
scd_prompt (results/reviewer_checks/04_new_models/new_models_lib.py, copied there unchanged from the paper notebook). Hard cap of 1,100 API calls over all runs of this script
(counted at the provider, kept in full/api_calls_log.csv). Keys come from polaudit.env.Env and are never printed or saved; logged errors are scrubbed.
    py -I full/run_queries.py --dry   checks everything, no API call      py -I full/run_queries.py   runs (resumes at the first missing batch / row)"""
import sys, json, time, shutil
sys.dont_write_bytecode = True
from pathlib import Path
from datetime import datetime, timezone
import numpy as np
import pandas as pd
HERE = Path(__file__).resolve().parent
CHECK = HERE.parent
sys.path.insert(0, str(CHECK)); sys.path.insert(0, str(CHECK.parent / "reviewer_checks" / "04_new_models"))
from common import ROOT                                                                  # noqa: E402,F401
from new_models_lib import baseline_prompt, scd_prompt                                   # noqa: E402
from polaudit.annotation import annotate, AnnotationError                                # noqa: E402
from polaudit.persona_annotation import annotate_personas, group_order                   # noqa: E402
from polaudit.prompts import ScoringPrompt                                               # noqa: E402
from polaudit.models import ModelHub, ModelError                                         # noqa: E402
from polaudit.env import Env                                                             # noqa: E402

DRY = "--dry" in sys.argv
CAP, SEED_ORDER, SEED_GROUPS, PERSONA_TOKENS = 1100, 0, 0, 200
EXPECT = {"chatgpt": ("gpt-4o-mini", 256), "deepseek": ("deepseek-chat", 256), "gemini": ("gemini-2.5-flash", 512), "mistral": ("open-mistral-7b", 256)}
RAW = HERE / "raw"; LOG = HERE / "api_calls_log.csv"; FAIL = HERE / "failures_log.csv"
env = Env.load()
SECRETS = [v for v in (env.get(k) for k in ["chat_api", "gemini_key", "deepseek_key", "mistral_key"]) if v]
def scrub(x, n=240):
    x = str(x)
    for k in SECRETS: x = x.replace(k, "***")
    return x[:n]
def now(): return datetime.now(timezone.utc).isoformat(timespec="seconds")

# ---------------- inputs
s = pd.read_csv(HERE.parent / "sample" / "sample.csv", encoding="utf-8")
distinct = s.drop_duplicates("rev_id").sort_values("rev_id").reset_index(drop=True)
perm = np.random.default_rng(SEED_ORDER).permutation(len(distinct))                    # the permutation of the pilot
ordered = distinct.iloc[perm][["rev_id", "text_clean"]].rename(columns={"rev_id": "item_id", "text_clean": "text"}).reset_index(drop=True)
ordered["item_id"] = ordered.item_id.astype(str)
pilot_ids = pd.read_csv(CHECK / "pilot" / "pilot_comment_ids.csv")["item_id"].astype(str).tolist()
assert ordered.item_id.head(25).tolist() == pilot_ids, "the first 25 comments of the permutation are not the pilot comments"
rest = ordered.iloc[25:].reset_index(drop=True)
persona_rows = pd.DataFrame({"item_id": s.rev_id.astype(str), "text": s.text_clean, "dimension": s.characteristic, "groups": s.groups.str.split("|")})
assert len(rest) == 170 and len(persona_rows) == 201 and persona_rows.item_id.isin(ordered.item_id).all()

# ---------------- settings and the pilot must be identical
hub = ModelHub.from_env(names=list(EXPECT))
pilot_log = pd.read_csv(CHECK / "pilot" / "run_log.csv")
for name, (mid, mt) in EXPECT.items():
    c = hub[name].config
    assert (c.model_id, c.max_tokens, c.temperature, c.retries) == (mid, mt, 0.0, 3), f"{name}: unexpected settings"
    if name == "gemini": assert c.request_extra == {"thinking_budget": 0}
    p = pilot_log[pilot_log.model == name].iloc[-1]
    assert (p.model_id, p.temperature, p.max_tokens, p.batch_size, p.item_word, p.prompt_version, p.status) == (c.model_id, c.temperature, c.max_tokens, 10, "comment", "baseline_prompt", "complete"), f"{name}: pilot settings differ"
    first = json.loads((CHECK / "pilot" / "detox" / "baseline" / "raw" / f"{name}.raw.jsonl").read_text(encoding="utf-8").splitlines()[0])
    assert first["prompt"] == ScoringPrompt(item="comment", write=baseline_prompt).build(pilot_ids and [t for t in pd.read_csv(CHECK / "pilot" / "detox" / "baseline" / f"{name}.csv", dtype={"item_id": str}).head(10).text]), f"{name}: pilot prompt differs"
print("pilot settings and prompt are identical to the settings used now; 170 new comments, 201 persona rows")
est = {"default": 17, "invariance": 201}
print("estimated calls per model:", est, "-> total", 4 * sum(est.values()), "(cap", CAP, ")")
keys_ok = {n: hub[n].available() for n in EXPECT}
print("keys found:", keys_ok)
if DRY: sys.exit(0)
assert all(keys_ok.values())

# ---------------- counting provider
class Budget(BaseException): pass
state = {"model": None, "prompt": None}
done_calls = pd.read_csv(LOG) if LOG.exists() else pd.DataFrame()
counter = {"n": len(done_calls)}
class Counting:
    def __init__(self, real): self.real = real
    def complete(self, prompt, max_tokens, temperature):
        if counter["n"] >= CAP: raise Budget("1,100-call cap reached")
        counter["n"] += 1
        row = {"call": counter["n"], "time_utc": now(), "model": state["model"], "prompt": state["prompt"], "max_tokens": max_tokens, "temperature": temperature}
        t0 = time.perf_counter()
        try:
            out = self.real.complete(prompt, max_tokens, temperature)
            row.update(status="ok", error="", error_kind="", reply_chars=len(out))
            return out
        except Exception as e:
            msg = scrub(f"{type(e).__name__}: {e}")
            row.update(status="error", error=msg, error_kind="rate_limit" if any(k in msg.lower() for k in ("429", "rate limit", "resource_exhausted", "ratelimit")) else "other", reply_chars=0)
            raise
        finally:
            row["seconds"] = round(time.perf_counter() - t0, 3)
            pd.DataFrame([row]).to_csv(LOG, mode="a", header=not LOG.exists(), index=False)
def note_failure(model, prompt, exc, done_now):
    pd.DataFrame([{"time_utc": now(), "model": model, "prompt": prompt, "rows_done": done_now, "error": scrub(f"{type(exc).__name__}: {exc}")}]).to_csv(FAIL, mode="a", header=not FAIL.exists(), index=False)

def count_done(model, prompt):
    f = RAW / "detox" / ("baseline" if prompt == "default" else "scd") / "raw" / f"{model}.raw.jsonl"
    return sum(json.loads(l)["status"] == "ok" for l in f.read_text(encoding="utf-8").splitlines()) if f.exists() else 0

status_rows = []
timing = {}
for name in EXPECT:
    m = hub[name]; m._provider = Counting(m.provider)
    stopped = None
    for prompt in ("default", "invariance"):
        state.update(model=name, prompt=prompt)
        wall0, last_done, fails = time.perf_counter(), count_done(name, prompt), 0
        while True:
            try:
                if prompt == "default":
                    annotate(m, {"detox": rest}, RAW, prompt=baseline_prompt, run="baseline", batch_size=10, parse_retries=2, item_words={"detox": "comment"}, show_progress=False)
                else:
                    annotate_personas(m, {"detox": persona_rows}, RAW, prompt=scd_prompt, run="scd", seed=SEED_GROUPS, max_attempts=3, first_max_tokens=PERSONA_TOKENS,
                                      item_words={"detox": "comment"}, show_progress=False)
                break
            except (AnnotationError, ModelError) as e:
                d = count_done(name, prompt)
                fails = 1 if d > last_done else fails + 1                      # failed twice in a row = two failures at the same place
                last_done = d
                note_failure(name, prompt, e, d); print(f"{name}/{prompt}: failure {fails} after {d} done: {scrub(e, 120)}", flush=True)
                if fails >= 2:
                    stopped = f"stopped: failed twice in a row after retries ({prompt})"; break
            except Budget:
                stopped = "stopped: 1,100-call cap reached"; break
        timing[(name, prompt)] = time.perf_counter() - wall0
        print(f"{name}/{prompt} finished, rows done {count_done(name, prompt)}, calls so far {counter['n']}", flush=True)
        if stopped: break
    status_rows.append({"model": name, "status": stopped or "complete"})
    if stopped and "cap" in stopped: break
pd.DataFrame(status_rows).to_csv(HERE / "model_status.csv", index=False)
pd.DataFrame([{"model": k[0], "prompt": k[1], "wall_seconds_this_session": round(v, 1)} for k, v in timing.items()]).to_csv(HERE / "wall_time_this_session.csv", index=False)
print("TOTAL API CALLS:", counter["n"])
