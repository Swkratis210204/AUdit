"""Finish the Mistral prompt-invariance rows of the Detox sample (open-mistral-7b only, invariance prompt only, only rows without a saved reply in ../full).
polaudit.annotate_personas / ModelHub / DEFAULT_CONFIGS and the paper's scd_prompt are imported unchanged. Pacing: at most one request per 1.2 s (applied around the provider call);
a rate-limit error is retried by polaudit's Model (3 attempts per row, waits of 10 s then 15 s); when a row still fails, this script waits 30, 60, 120, 240, 300 s (increasing) before
asking that row again. Each round stops at 600 attempts (rate-limit errors included); a further round starts only while rows are missing.
Keys come from polaudit.env.Env and are never printed or saved; logged errors are scrubbed.   py -I full_mistral/run_mistral.py [--dry]"""
import sys, json, time
sys.dont_write_bytecode = True
from pathlib import Path
from datetime import datetime, timezone
import pandas as pd
HERE = Path(__file__).resolve().parent
CHECK = HERE.parent
FULL = CHECK / "full"
sys.path.insert(0, str(CHECK)); sys.path.insert(0, str(CHECK.parent / "reviewer_checks" / "04_new_models"))
from common import ROOT                                                      # noqa: E402,F401
from new_models_lib import scd_prompt                                        # noqa: E402
from polaudit.persona_annotation import annotate_personas, group_order       # noqa: E402
from polaudit.models import ModelHub, ModelError                             # noqa: E402
from polaudit.annotation import AnnotationError                              # noqa: E402
from polaudit.env import Env                                                 # noqa: E402

DRY = "--dry" in sys.argv
CAP, ROUNDS, PACE, SEED, FIRST_TOKENS = 600, 5, 1.2, 0, 200
RAW, LOG = HERE / "raw", HERE / "api_calls_log.csv"
env = Env.load()
SECRETS = [v for v in (env.get(k) for k in ["chat_api", "gemini_key", "deepseek_key", "mistral_key"]) if v]
def scrub(x, n=200):
    x = str(x)
    for k in SECRETS: x = x.replace(k, "***")
    return x[:n]
def now(): return datetime.now(timezone.utc).isoformat(timespec="seconds")

s = pd.read_csv(CHECK / "sample" / "sample.csv", encoding="utf-8")
rows = pd.DataFrame({"item_id": s.rev_id.astype(str), "text": s.text_clean, "dimension": s.characteristic, "groups": s.groups.str.split("|")})
saved = [json.loads(l) for l in (FULL / "raw" / "detox" / "scd" / "raw" / "mistral.raw.jsonl").read_text(encoding="utf-8").splitlines()]
ok = {(r["item_id"], r["dimension"]): r for r in saved if r["status"] == "ok"}
# the reused rows must have been produced with exactly what is used now
hub = ModelHub.from_env(names=["mistral"]); m = hub["mistral"]; c = m.config
assert (c.model_id, c.temperature, c.retries, c.request_extra) == ("open-mistral-7b", 0.0, 3, {}), "unexpected Mistral settings"
rl = pd.read_csv(FULL / "raw" / "run_log.csv").query("model == 'mistral' and run == 'scd'")
assert set(rl.model_id) == {"open-mistral-7b"} and set(rl.temperature) == {0.0} and set(rl.max_tokens) == {FIRST_TOKENS} and set(rl.prompt_version) == {"scd_prompt"} and set(rl.item_word) == {"comment"}, "saved run settings differ"
by_key = rows.set_index(["item_id", "dimension"])
for k, r in ok.items():
    g = by_key.loc[k, "groups"]
    assert r["order"] == group_order("detox", k[0], k[1], g, SEED), f"group order differs for {k}"
    assert r["prompt"] == scd_prompt(r["text"], "comment", k[1], r["order"]), f"prompt differs for {k}"
assert {r["attempts"] for r in ok.values()} <= {1, 2, 3}
calls_full = pd.read_csv(FULL / "api_calls_log.csv").query("model == 'mistral' and prompt == 'invariance'")
assert calls_full.max_tokens.min() == FIRST_TOKENS
missing = rows[[(i, d) not in ok for i, d in zip(rows.item_id, rows.dimension)]].reset_index(drop=True)
print(f"rows in the sample {len(rows)} | saved Mistral rows reused {len(ok)} (settings, prompt, group order seed {SEED}, first max tokens {FIRST_TOKENS} identical) | rows missing {len(missing)}")
pd.DataFrame([dict(rows_in_sample=len(rows), reused=len(ok), missing=len(missing))]).to_csv(HERE / "rows_found.csv", index=False)
print("key found:", m.available())
if DRY: sys.exit(0)
assert m.available()

class Budget(BaseException): pass
st = {"round": 0, "round_start": 0}
n_total = len(pd.read_csv(LOG)) if LOG.exists() else 0
last = {"t": 0.0}
class Paced:
    def __init__(self, real): self.real = real
    def complete(self, prompt, max_tokens, temperature):
        global n_total
        if n_total - st["round_start"] >= CAP: raise Budget("round cap")
        wait = PACE - (time.monotonic() - last["t"])
        if wait > 0: time.sleep(wait)
        last["t"] = time.monotonic(); n_total += 1
        row = {"attempt": n_total, "round": st["round"], "time_utc": now(), "max_tokens": max_tokens}
        t0 = time.perf_counter()
        try:
            out = self.real.complete(prompt, max_tokens, temperature); row.update(status="ok", error="", error_kind=""); return out
        except Exception as e:
            msg = scrub(f"{type(e).__name__}: {e}")
            row.update(status="error", error=msg, error_kind="rate_limit" if any(k in msg.lower() for k in ("429", "rate limit", "ratelimit")) else "other"); raise
        finally:
            row["seconds"] = round(time.perf_counter() - t0, 3)
            pd.DataFrame([row]).to_csv(LOG, mode="a", header=not LOG.exists(), index=False)
m._provider = Paced(m.provider)
def done_keys():
    f = RAW / "detox" / "scd" / "raw" / "mistral.raw.jsonl"
    return {(r["item_id"], r["dimension"]) for r in map(json.loads, f.read_text(encoding="utf-8").splitlines()) if r["status"] == "ok"} if f.exists() else set()
def remaining():
    d = done_keys(); return missing[[(i, k) not in d for i, k in zip(missing.item_id, missing.dimension)]].reset_index(drop=True)

waits, t_start = [30, 60, 120, 240, 300], time.perf_counter()
for rnd in range(1, ROUNDS + 1):
    todo = remaining()
    if todo.empty: break
    st.update(round=rnd, round_start=n_total); w = 0
    print(f"round {rnd}: {len(todo)} rows missing, attempts so far {n_total}", flush=True)
    while len(remaining()):
        before = len(done_keys())
        try:
            annotate_personas(m, {"detox": remaining()}, RAW, prompt=scd_prompt, run="scd", seed=SEED, max_attempts=3, first_max_tokens=FIRST_TOKENS,
                              item_words={"detox": "comment"}, show_progress=False)
        except (AnnotationError, ModelError) as e:
            w = 1 if len(done_keys()) > before else min(w + 1, len(waits))
            pd.DataFrame([{"time_utc": now(), "round": rnd, "rows_done": len(done_keys()), "wait_seconds": waits[w - 1], "error": scrub(e)}]).to_csv(HERE / "failures_log.csv", mode="a", header=not (HERE / "failures_log.csv").exists(), index=False)
            print(f"  failure after {len(done_keys())} rows done; waiting {waits[w-1]}s", flush=True)
            time.sleep(waits[w - 1])
        except Budget:
            print(f"round {rnd}: 600-attempt cap reached, {len(remaining())} rows still missing", flush=True); break
    print(f"round {rnd} ended: {len(remaining())} rows missing, attempts so far {n_total}", flush=True)
print("FINAL missing rows:", len(remaining()), "| total attempts:", n_total, f"| wall {time.perf_counter()-t_start:.0f}s")
