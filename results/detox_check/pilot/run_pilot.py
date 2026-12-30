"""Part 2: pilot, 25 comments x 4 models, default prompt only. polaudit.annotate / ModelHub / DEFAULT_CONFIGS are imported unchanged; the default prompt is the paper's
baseline_prompt from results/reviewer_checks/04_new_models/new_models_lib.py (copied there unchanged from the paper notebook). A hard cap of 20 API calls (counted at the provider) is
enforced by a thin wrapper that only counts and logs. Keys are read by polaudit.env.Env and never printed or saved (all logged errors are scrubbed)."""
import sys, json, time
sys.dont_write_bytecode = True
from pathlib import Path
import numpy as np
import pandas as pd
HERE = Path(__file__).resolve().parent
CHECK = HERE.parent
sys.path.insert(0, str(CHECK)); sys.path.insert(0, str(CHECK.parents[0] / "reviewer_checks" / "04_new_models"))
from common import ROOT                                           # noqa: E402,F401
from new_models_lib import baseline_prompt                        # noqa: E402  (paper's default prompt, unchanged)
from polaudit.annotation import annotate, AnnotationError         # noqa: E402
from polaudit.models import ModelHub, ModelError                  # noqa: E402
from polaudit.env import Env                                      # noqa: E402

SEED, N, CAP = 0, 25, 20
EXPECT = {"chatgpt": ("gpt-4o-mini", 256), "deepseek": ("deepseek-chat", 256), "gemini": ("gemini-2.5-flash", 512), "mistral": ("open-mistral-7b", 256)}
KEY_NAMES = ["chat_api", "gemini_key", "deepseek_key", "mistral_key"]
env = Env.load()
SECRETS = [v for v in (env.get(k) for k in KEY_NAMES) if v]
def scrub(x, n=200):
    x = str(x)
    for k in SECRETS: x = x.replace(k, "***")
    return x[:n]

class Budget(BaseException):                 # not an Exception, so Model.complete's retry loop does not swallow it
    pass
CALLS = []                                   # one row per API call (no text)
class Counting:
    def __init__(self, real, name): self.real, self.name = real, name
    def complete(self, prompt, max_tokens, temperature):
        if len(CALLS) >= CAP: raise Budget("call cap reached")
        row = {"call": len(CALLS) + 1, "model": self.name, "max_tokens": max_tokens, "temperature": temperature, "prompt_chars": len(prompt)}
        CALLS.append(row)
        try:
            out = self.real.complete(prompt, max_tokens, temperature)
        except Exception as e:
            row.update(status="error", error=scrub(f"{type(e).__name__}: {e}")); raise
        row.update(status="ok", reply_chars=len(out)); return out

# ---- the 25 comments
s = pd.read_csv(HERE.parent / "sample" / "sample.csv", encoding="utf-8")
distinct = s.drop_duplicates("rev_id").sort_values("rev_id").reset_index(drop=True)
perm = np.random.default_rng(SEED).permutation(len(distinct))
pilot = distinct.iloc[perm[:N]][["rev_id", "text_clean"]].rename(columns={"rev_id": "item_id", "text_clean": "text"}).reset_index(drop=True)
pilot["item_id"] = pilot.item_id.astype(str)
pilot.drop(columns="text").to_csv(HERE / "pilot_comment_ids.csv", index=False)
inputs = {"detox": pilot}

hub = ModelHub.from_env(names=list(EXPECT))
status = []
for name, (mid, mt) in EXPECT.items():
    cfg = hub[name].config
    assert (cfg.model_id, cfg.max_tokens, cfg.temperature) == (mid, mt, 0.0), f"{name}: {(cfg.model_id, cfg.max_tokens, cfg.temperature)}"
    if name == "gemini": assert cfg.request_extra == {"thinking_budget": 0}
print("settings as in the main runs:", {n: (hub[n].config.model_id, hub[n].config.max_tokens, hub[n].config.temperature) for n in EXPECT})

for name in EXPECT:
    m = hub[name]
    if not m.available():
        status.append(dict(model=name, status="not run: no API key found")); print(name, "no key"); continue
    m._provider = Counting(m.provider, name)
    fails, note = 0, "complete"
    while True:
        try:
            annotate(m, inputs, HERE, prompt=baseline_prompt, run="baseline", batch_size=10, parse_retries=2, item_words={"detox": "comment"}, show_progress=False)
            break
        except (AnnotationError, ModelError) as e:
            fails += 1; print(f"{name}: failure {fails}: {scrub(e)}")
            if fails >= 2: note = "stopped after two failures in a row (after retries)"; break
        except Budget:
            note = "stopped: 20-call cap reached"; break
    status.append(dict(model=name, status=note, failures=fails)); print(name, note, "| calls so far", len(CALLS))
    if note.startswith("stopped: 20"): break
pd.DataFrame(CALLS).to_csv(HERE / "api_calls_log.csv", index=False)
pd.DataFrame(status).to_csv(HERE / "model_status.csv", index=False)
print("TOTAL API CALLS:", len(CALLS))
