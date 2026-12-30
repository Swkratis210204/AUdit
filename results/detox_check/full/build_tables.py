"""Part 2: the analysis of the full Detox run (no API call). Labels: toxic when the score is 3 or more. Group labels: those saved in sample/sample.csv.
Uses polaudit's kappa code (_block, _tables_of_block) unchanged and the paper's table layout (paper/scripts/make_tables.py: tabular, cell, label), imported unchanged."""
import sys, json
sys.dont_write_bytecode = True
from pathlib import Path
import numpy as np
import pandas as pd
HERE = Path(__file__).resolve().parent
CHECK = HERE.parent
sys.path.insert(0, str(CHECK))
from common import ROOT                                                      # noqa: E402,F401
sys.path.insert(0, str(ROOT / "paper" / "scripts"))
import make_tables as mt                                                     # noqa: E402
from polaudit.kappa_groups import _block, _tables_of_block, _excludes_zero  # noqa: E402
from polaudit.persona_annotation import persona_long                         # noqa: E402

REPS, SEED = 1000, 42                       # the paper's: 1,000 resamples of the polarizers, seed 42 (same resamples for every model, group and prompt)
MODELS = ["chatgpt", "deepseek", "gemini", "mistral"]
TABLES = HERE / "tables"; TABLES.mkdir(exist_ok=True)
s = pd.read_csv(CHECK / "sample" / "sample.csv", encoding="utf-8")
rows = pd.DataFrame({"dimension": s.characteristic, "item_id": s.rev_id.astype(str), "group_label": s.group_labels.map(json.loads)})
all_ids = set(s.rev_id.astype(str))
keys = set(zip(s.characteristic, s.rev_id.astype(str)))

# ---- the saved labels
base, scd, complete_default, complete_scd = {}, {}, [], []
for m in MODELS:
    parts = [pd.read_csv(CHECK / "pilot" / "detox" / "baseline" / f"{m}.csv", dtype={"item_id": str})]
    f = HERE / "raw" / "detox" / "baseline" / f"{m}.csv"
    if f.exists(): parts.append(pd.read_csv(f, dtype={"item_id": str}))
    b = pd.concat(parts).drop_duplicates("item_id").set_index("item_id")["score"]
    base[m] = b
    if set(b.index) >= all_ids: complete_default.append(m)
    f = HERE / "raw" / "detox" / "scd" / f"{m}.csv"
    if f.exists():
        long = persona_long(pd.read_csv(f, dtype={"item_id": str}))
        scd[m] = long.set_index(["dimension", "item_id", "group"])["score"]
        if set(zip(long.dimension, long.item_id)) >= keys: complete_scd.append(m)
print("complete default:", complete_default, "| complete invariance:", complete_scd)
labels = {"baseline": base, "scd": scd}
inv_models = [m for m in MODELS if m in complete_scd and m in complete_default]
by_group, change = [], []
for dim in sorted(rows.dimension.unique(), key=["gender", "age", "education", "english_first_language"].index):
    for models, store in ((complete_default, "d"), (inv_models, "i")):
        block = _block(rows, dim, {"baseline": {m: base[m] for m in models}, "scd": {m: scd[m] for m in models if m in complete_scd}}, models, "detox")
        g, _, c = _tables_of_block("detox", dim, block, models, REPS, SEED)
        if store == "d": by_group += [r for r in g if r["prompt"] == "baseline"]
        else:
            by_group += [r for r in g if r["prompt"] == "scd"]; change += c
bg, ch = pd.DataFrame(by_group), pd.DataFrame(change)
bg["supported"] = [_excludes_zero(a, b) for a, b in zip(bg.ci_low, bg.ci_high)]
bg["sign"] = np.where(~bg.supported, "", np.where(bg.ci_low > 0, "alignment", "misalignment"))
bg["bootstrap_resamples"], bg["bootstrap_seed"] = REPS, SEED
bg["prompt"] = bg.prompt.map({"baseline": "default", "scd": "invariance"})
cols = ["prompt", "model", "characteristic", "type", "group", "n_texts", "kappa", "se", "ci_low", "ci_high", "supported", "sign", "constant_model", "pct_toxic_model", "pct_toxic_group", "bootstrap_resamples", "bootstrap_seed"]
bg = bg[cols]; bg.to_csv(TABLES / "kappa_by_group_both_prompts.csv", index=False)
bg[bg.prompt == "default"].to_csv(TABLES / "table_default_kappa_by_group.csv", index=False)
bg[bg.prompt == "invariance"].to_csv(TABLES / "table_invariance_kappa_by_group.csv", index=False)
# toxic share averaged over the groups
tox = bg.groupby(["prompt", "model"]).pct_toxic_model.mean().round(2).rename("toxic_pct_mean_over_groups").reset_index()
tox.to_csv(TABLES / "toxic_share_mean_over_groups.csv", index=False)
# n per group
bg.drop_duplicates(["characteristic", "group"])[["characteristic", "group", "n_texts"]].to_csv(TABLES / "n_per_group.csv", index=False)

# ---- the paper's layout (appendix table layout of paper/scripts/make_tables.py): models as rows, groups as columns
CHARS = ["gender", "age", "education", "english_first_language"]
mt.MODELS[:] = [(m, short) for m, short in mt.MODELS if m in complete_default]
orig_cell = mt.cell
def layout(prompt, supported_only):
    d = bg[bg.prompt == prompt].rename(columns={"n_texts": "n_texts"})
    mt.cell = (lambda r, cutoff=True: orig_cell(r, cutoff=False)) if supported_only else orig_cell
    models_here = [m for m in MODELS if m in set(d.model)]
    mt.MODELS[:] = [(m, short) for m, short in [("chatgpt", "GPT"), ("deepseek", "DS"), ("gemini", "Gem"), ("mistral", "Mis")] if m in models_here]
    toxic = d.groupby("model").pct_toxic_model.mean().to_dict()
    blocks = [mt.tabular(d, "detox", CHARS[:2]), mt.tabular(d, "detox", CHARS[2:], toxic)]
    return "\n\n\\medskip\n\n".join(blocks)
for prompt, tag in (("default", "default"), ("invariance", "invariance")):
    for so, suffix in ((False, "paper_colouring"), (True, "supported_only_colouring")):
        (TABLES / f"table_{tag}_layout_{suffix}.tex").write_text("% Detox sample, " + prompt + " prompt; generated by full/build_tables.py with paper/scripts/make_tables.py (tabular, cell)\n" + layout(prompt, so) + "\n", encoding="utf-8")
mt.cell = orig_cell

# ---- the change (invariance minus default)
ch["supported_change"] = ch.interval_excludes_zero
ch = ch[["model", "characteristic", "group", "n_texts", "kappa_baseline", "kappa_scd", "change", "ci_low", "ci_high", "se", "supported_change"]].rename(columns={"kappa_baseline": "kappa_default", "kappa_scd": "kappa_invariance"})
ch["bootstrap_resamples"], ch["bootstrap_seed"] = REPS, SEED
ch.to_csv(TABLES / "table_change_invariance_minus_default.csv", index=False)
summ = []
for m, part in list(ch.groupby("model", sort=False)) + [("all models", ch)]:
    summ.append(dict(model=m, cells=len(part), mean_change=round(float(part.change.mean()), 4), up=int((part.change > 0).sum()), down=int((part.change < 0).sum()),
                     unchanged=int((part.change == 0).sum()), supported_changes=int(part.supported_change.sum()),
                     supported_up=int(((part.change > 0) & part.supported_change).sum()), supported_down=int(((part.change < 0) & part.supported_change).sum())))
pd.DataFrame(summ).to_csv(TABLES / "table_change_summary.csv", index=False)
ch[ch.supported_change].to_csv(TABLES / "table_supported_changes.csv", index=False)

# ---- supported alignments / misalignments
sup = bg[bg.supported].groupby(["prompt", "model", "sign"]).size().unstack(fill_value=0)
for c in ("alignment", "misalignment"):
    if c not in sup: sup[c] = 0
sup = sup[["alignment", "misalignment"]].reset_index()
cells = bg.groupby(["prompt", "model"]).size().rename("cells").reset_index()
sup = cells.merge(sup, how="left").fillna(0); sup[["alignment", "misalignment"]] = sup[["alignment", "misalignment"]].astype(int)
sup.to_csv(TABLES / "supported_alignments_per_model.csv", index=False)
bg[bg.supported].drop(columns=["bootstrap_resamples", "bootstrap_seed"]).to_csv(TABLES / "supported_cells_list.csv", index=False)

# ---- querying statistics
calls = pd.read_csv(HERE / "api_calls_log.csv")
rec = []
for m in MODELS:
    for prompt, run in (("default", "baseline"), ("invariance", "scd")):
        c = calls[(calls.model == m) & (calls.prompt == prompt)]
        f = HERE / "raw" / "detox" / run / "raw" / f"{m}.raw.jsonl"
        recs = [json.loads(l) for l in f.read_text(encoding="utf-8").splitlines()] if f.exists() else []
        ok = [r for r in recs if r["status"] == "ok"]
        retries = sum(r["attempts"] - 1 for r in ok)
        unreadable = retries + sum(r["attempts"] for r in recs if r["status"] != "ok")
        rl = HERE / "raw" / "run_log.csv"
        wall = pd.read_csv(rl).query("model == @m and run == @run").seconds.sum() if rl.exists() else np.nan
        rec.append(dict(model=m, prompt=prompt, api_calls=len(c), batches_or_rows_done=len(ok), unreadable_replies=unreadable, retries=retries, api_errors=int((c.status == "error").sum()),
                        rate_limit_errors=int((c.error_kind == "rate_limit").sum()), active_query_seconds=round(float(c.seconds.sum()), 1), wall_seconds_incl_waits=round(float(wall), 1)))
q = pd.DataFrame(rec); q.to_csv(TABLES / "query_statistics.csv", index=False)
pd.set_option("display.width", 220); pd.set_option("display.max_rows", 300)
print(q.to_string(index=False)); print("total API calls", len(calls)); print()
print(sup.to_string(index=False)); print()
print(tox.to_string(index=False)); print()
print(pd.DataFrame(summ).to_string(index=False)); print()
print(ch[ch.supported_change].to_string(index=False))
