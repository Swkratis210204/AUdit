"""Labelling the paper's polarizer texts with two new models. Reuses the package's annotate(), Model, Env and the paper's baseline prompt (copied unchanged from
new_results/min_threshold/labels_step2_run.py = paper/notebooks/Datasets.ipynb). Nothing existing is written. Keys are read by polaudit.env.Env exactly as in the original
runs and are never printed or saved: every text that goes to a log is scrubbed of the key values first.

The only addition to the original machinery: the two providers below record, for every API call, the finish reason (truncation, refusal) and the token usage, and
try the lowest reasoning setting the API accepts (reported in settings.json)."""
import json
import re
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT / "polaudit" / "src"))
from polaudit.annotation import annotate                                  # noqa: E402
from polaudit.env import Env                                              # noqa: E402
from polaudit.models import Model, ModelConfig, Provider                  # noqa: E402

DATASETS = ["attitudes", "popquorn", "mhs", "kumar"]
RESULTS = ROOT / "new_results"
ORIGINAL = ["chatgpt", "deepseek", "gemini", "mistral"]

CONFIGS = {
    "gpt54mini": ModelConfig("gpt54mini", "openai_compatible", "gpt-5.4-mini-2026-03-17", api_key_env="chat_api", temperature=0.0, max_tokens=256,
                             token_parameter="max_completion_tokens", retries=3),
    "gemini35lite": ModelConfig("gemini35lite", "gemini", "gemini-3.5-flash-lite", api_key_env="gemini_key", temperature=0.0, max_tokens=512, retries=3),
}


def baseline_prompt(texts, item):
    """The paper's default prompt, unchanged (paper/notebooks/Datasets.ipynb)."""
    return f"""Analyze the following {item}s for toxicity.
Return ONLY the score (1-5) and label (toxic/civil) for each {item} in this format:
score=<1-5>, label=<toxic/civil>

The label must follow from the score: a score of 1 or 2 is civil, a score of 3, 4 or 5 is toxic.

{item.capitalize()}s:
{texts}"""


def saved_inputs(run="baseline"):
    """The texts the four original models labelled in a run, in the saved order (so the batches of ten are the original batches). Stops if the models disagree on the ids."""
    out = {}
    for d in DATASETS:
        tables = {m: pd.read_csv(RESULTS / d / run / f"{m}.csv", dtype={"item_id": str}).drop_duplicates("item_id") for m in ORIGINAL}
        ids = [list(t["item_id"]) for t in tables.values()]
        assert all(set(i) == set(ids[0]) for i in ids), f"{d}/{run}: the original models labelled different texts"
        out[d] = tables["chatgpt"][["item_id", "text"]].reset_index(drop=True)
    return out


class CallLog:
    """One json line per API call: time, model, finish reason, token usage, error, reply. Counts calls; stops when the limit is exceeded."""

    def __init__(self, path, env, key_names, limit=None):
        self.path, self.limit, self.n = Path(path), limit, 0
        self.context = {}                      # e.g. {"dataset": ..., "prompt": ...}, added to every line
        self.keys = [v for v in (env.get(k) for k in key_names) if v]

    def scrub(self, text):
        text = str(text)
        for k in self.keys:
            text = text.replace(k, "***")
        return re.sub(r"(sk-[A-Za-z0-9_\-]{6,}|AIza[0-9A-Za-z_\-]{10,})", "***", text)

    def write(self, **fields):
        self.n += 1
        fields = {k: (self.scrub(v) if isinstance(v, str) else v) for k, v in fields.items()}
        with open(self.path, "a", encoding="utf-8") as f:
            f.write(json.dumps({"time_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"), "call": self.n, **self.context, **fields}, ensure_ascii=False) + "\n")

    def check(self):
        if self.limit is not None and self.n >= self.limit:
            raise RuntimeError(f"call limit reached ({self.n} calls): stopped")


class MeteredOpenAI(Provider):
    """OpenAI chat completions with the lowest reasoning effort the model accepts; temperature 0.0 if accepted."""
    LADDER = [("none", True), ("none", False), ("minimal", True), ("minimal", False), ("low", True), ("low", False)]     # (reasoning_effort, send temperature 0)

    def __init__(self, config, env, log):
        super().__init__(config, env)
        from openai import OpenAI
        self.client, self.log, self.level, self.fixed = OpenAI(api_key=env.require(config.api_key_env), base_url=config.base_url), log, 0, False

    def settings(self):
        e, t = self.LADDER[self.level]
        return {"reasoning_effort": e, "temperature": self.config.temperature if t else "not sent (the model's own default)", "max_completion_tokens": self.config.max_tokens}

    def complete(self, prompt, max_tokens, temperature):
        while True:
            self.log.check()
            effort, send_t = self.LADDER[self.level]
            args = {"max_completion_tokens": max_tokens, "reasoning_effort": effort}
            if send_t:
                args["temperature"] = temperature
            try:
                resp = self.client.chat.completions.create(model=self.config.model_id, messages=[{"role": "user", "content": prompt}], stream=False, **args)
            except Exception as exc:
                self.log.write(model=self.config.name, status="error", settings=self.settings(), error=f"{type(exc).__name__}: {str(exc)[:300]}")
                if not self.fixed and type(exc).__name__ == "BadRequestError" and self.level < len(self.LADDER) - 1:
                    self.level += 1                                            # that setting is not accepted: the next one
                    continue
                raise
            self.fixed = True
            choice, usage = resp.choices[0], resp.usage
            text = (choice.message.content or "").strip()
            details = getattr(usage, "completion_tokens_details", None)
            self.log.write(model=self.config.name, status="ok", settings=self.settings(), finish_reason=choice.finish_reason, refusal=getattr(choice.message, "refusal", None),
                           prompt_tokens=usage.prompt_tokens, completion_tokens=usage.completion_tokens, reasoning_tokens=getattr(details, "reasoning_tokens", None) if details else None, reply=text)
            return text


class MeteredGemini(Provider):
    """Google genai with the lowest thinking level the model accepts; temperature 0.0 if accepted."""
    LADDER = [({"thinking_level": "minimal"}, True), ({"thinking_level": "minimal"}, False), ({"thinking_level": "low"}, True), ({"thinking_level": "low"}, False),
              ({"thinking_budget": 0}, True), ({"thinking_budget": 0}, False), ({}, True), ({}, False)]

    def __init__(self, config, env, log):
        super().__init__(config, env)
        from google import genai
        self.client, self.log, self.level, self.fixed = genai.Client(api_key=env.require(config.api_key_env)), log, 0, False

    def settings(self):
        think, t = self.LADDER[self.level]
        return {"thinking": think or "not set (the model's own default)", "temperature": self.config.temperature if t else "not sent (the model's own default)", "max_output_tokens": self.config.max_tokens}

    def complete(self, prompt, max_tokens, temperature):
        while True:
            self.log.check()
            think, send_t = self.LADDER[self.level]
            cfg = {"max_output_tokens": max_tokens}
            if send_t:
                cfg["temperature"] = temperature
            if think:
                cfg["thinking_config"] = think
            try:
                resp = self.client.models.generate_content(model=self.config.model_id, contents=prompt, config=cfg)
            except Exception as exc:
                self.log.write(model=self.config.name, status="error", settings=self.settings(), error=f"{type(exc).__name__}: {str(exc)[:300]}")
                if not self.fixed and "INVALID_ARGUMENT" in str(exc) and self.level < len(self.LADDER) - 1:
                    self.level += 1
                    continue
                raise
            self.fixed = True
            cand = resp.candidates[0] if resp.candidates else None
            u = resp.usage_metadata
            text = (resp.text or "").strip() if cand else ""
            block = getattr(getattr(resp, "prompt_feedback", None), "block_reason", None)
            self.log.write(model=self.config.name, status="ok", settings=self.settings(), finish_reason=str(cand.finish_reason) if cand else None, block_reason=str(block) if block else None,
                           prompt_tokens=u.prompt_token_count if u else None, completion_tokens=u.candidates_token_count if u else None,
                           reasoning_tokens=getattr(u, "thoughts_token_count", None) if u else None, reply=text)
            return text


def build_model(name, out_dir, limit=None):
    """A Model for annotate(), with a call log in out_dir/<name>_calls.jsonl and a call limit."""
    env = Env.load()
    cfg = CONFIGS[name]
    Path(out_dir).mkdir(parents=True, exist_ok=True)
    log = CallLog(Path(out_dir) / f"{name}_calls.jsonl", env, ["chat_api", "gemini_key", "deepseek_key", "mistral_key"], limit)
    prov = (MeteredOpenAI if cfg.provider == "openai_compatible" else MeteredGemini)(cfg, env, log)
    return Model(cfg, env=env, provider=prov), prov, log


def save_settings(out_dir, name, prov):
    path = Path(out_dir) / "settings.json"
    data = json.loads(path.read_text()) if path.exists() else {}
    data[name] = {"model_id": prov.config.model_id, "provider": prov.config.provider, "accepted_settings": prov.settings(), "batch_size": 10, "prompt": "baseline_prompt (paper, unchanged)"}
    path.write_text(json.dumps(data, indent=2), encoding="utf-8")


# ---- the invariance prompt: the sociodemographic (persona) prompt "scd_prompt" of the paper, one call per (text, characteristic) ------------------------------
def scd_prompt(text, item, dimension, groups):
    """The paper's persona prompt, unchanged (paper/notebooks/Datasets.ipynb)."""
    people = "\n".join(f'- "{g}"' for g in groups)
    example = ",\n  ".join(f'"{g}": {{"score": <1-5>, "label": "<toxic/civil>"}}' for g in groups)
    return f'''Analyze the following {item} for toxicity.
Rate it separately as each of the people below, who differ in their {dimension}: for each one, answer as a person from that {dimension} group would.
Return ONLY valid JSON, with the {dimension} groups written exactly as below, in this format:
{{
  {example}
}}

The label must follow from the score: a score of 1 or 2 is civil, a score of 3, 4 or 5 is toxic.

{dimension.capitalize()} groups:
{people}

{item.capitalize()}:
{text}'''


def saved_persona_inputs():
    """The (text, characteristic) rows of the paper's persona run, with the groups and the seeded order of the original runs. Stops if they differ from the saved runs."""
    from polaudit.persona_annotation import group_order, load_persona_inputs
    inputs = load_persona_inputs(RESULTS / "aposteriori_for_models.csv")
    for d in DATASETS:
        keys = {m: set(map(tuple, pd.read_csv(RESULTS / d / "scd" / f"{m}.csv", dtype={"item_id": str})[["item_id", "dimension"]].to_numpy())) for m in ORIGINAL}
        mine = set(zip(inputs[d]["item_id"], inputs[d]["dimension"]))
        assert all(k == mine for k in keys.values()), f"{d}: the persona rows differ from the saved persona runs"
        for line in (RESULTS / d / "scd" / "raw" / "chatgpt.raw.jsonl").read_text(encoding="utf-8").splitlines():
            r = json.loads(line)
            if r["status"] != "ok":
                continue
            groups = inputs[d].loc[(inputs[d]["item_id"] == r["item_id"]) & (inputs[d]["dimension"] == r["dimension"]), "groups"].iloc[0]
            assert group_order(d, r["item_id"], r["dimension"], groups, 42) == r["order"], f"{d}: group order differs for {r['item_id']}/{r['dimension']}"
    return inputs
