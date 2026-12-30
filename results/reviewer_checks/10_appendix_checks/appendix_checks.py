"""Read-only appendix checks on saved six-model agreement and supported alignments."""
import sys, itertools
sys.dont_write_bytecode = True
from pathlib import Path
import pandas as pd

HERE = Path(__file__).resolve().parent
BASE = HERE.parent / "04_new_models"
RES = BASE / "tables_and_figures" / "results"
SUP = pd.read_csv(BASE / "family_comparison" / "supported_alignments.csv")
OLD = ["chatgpt", "deepseek", "gemini", "mistral"]
NEW = ["gpt54mini", "gemini35lite"]
ALL6 = OLD + NEW
LAB = {"chatgpt": "ChatGPT", "deepseek": "DeepSeek", "gemini": "Gemini", "mistral": "Mistral",
       "gpt54mini": "GPT-5.4", "gemini35lite": "Gem-3.5"}
INV = {v: k for k, v in LAB.items()}
rows = []   # summary: check, item, expected, computed, match

def rec(check, item, expected, computed):
    rows.append(dict(check=check, item=item, expected=expected, computed=computed,
                     match="" if expected is None else ("yes" if str(expected) == str(computed) else "NO")))

# ---------------- Check 1 ----------------
pw = {}
for p in ("default", "invariance"):
    d = pd.read_csv(RES / f"agreement_pairwise_{p}.csv")
    d["pair"] = [frozenset(x) for x in zip(d.model_a, d.model_b)]
    pw[p] = d
def group_pairs(name):
    if name == "newer_vs_original_noMistral":
        return [frozenset((a, b)) for a in NEW for b in OLD if b != "mistral"]
    if name == "original_vs_original_noMistral":
        return [frozenset(c) for c in itertools.combinations([m for m in OLD if m != "mistral"], 2)]
    if name == "mistral_with_every_other":
        return [frozenset(("mistral", m)) for m in ALL6 if m != "mistral"]
GROUPS = ["newer_vs_original_noMistral", "original_vs_original_noMistral", "mistral_with_every_other"]
c1 = []
for p in pw:
    for g in GROUPS:
        sub = pw[p][pw[p].pair.isin(group_pairs(g))]
        for metric in ("spearman", "kappa"):
            for scope, s in (("all4", sub), ("noMHS", sub[sub.dataset != "mhs"])):
                lo, hi = s[metric].min(), s[metric].max()
                il, ih = s.loc[s[metric].idxmin()], s.loc[s[metric].idxmax()]
                c1.append(dict(prompt=p, group=g, metric=metric, datasets=scope, n_values=len(s),
                               min=round(lo, 4), max=round(hi, 4),
                               min_at=f"{il.dataset}:{LAB[il.model_a]}-{LAB[il.model_b]}",
                               max_at=f"{ih.dataset}:{LAB[ih.model_a]}-{LAB[ih.model_b]}",
                               min_2dp=f"{lo:.2f}", max_2dp=f"{hi:.2f}"))
c1 = pd.DataFrame(c1); c1.to_csv(HERE / "check1_agreement_ranges.csv", index=False)
EXP1 = [("default","newer_vs_original_noMistral","spearman","all4","0.60","0.85"),
        ("default","original_vs_original_noMistral","spearman","all4","0.67","0.83"),
        ("default","mistral_with_every_other","spearman","all4","0.31","0.72"),
        ("default","newer_vs_original_noMistral","kappa","noMHS","0.38","0.79"),
        ("default","original_vs_original_noMistral","kappa","noMHS","0.34","0.74"),
        ("invariance","newer_vs_original_noMistral","spearman","all4","0.44","0.81"),
        ("invariance","original_vs_original_noMistral","spearman","all4","0.46","0.79"),
        ("invariance","mistral_with_every_other","spearman","all4","0.12","0.52"),
        ("invariance","newer_vs_original_noMistral","kappa","noMHS","0.37","0.73"),
        ("invariance","original_vs_original_noMistral","kappa","noMHS","0.54","0.70")]
for p, g, m, sc, lo, hi in EXP1:
    r = c1[(c1.prompt == p) & (c1.group == g) & (c1.metric == m) & (c1.datasets == sc)].iloc[0]
    rec(1, f"{p} {m} {sc} {g}", f"{lo} to {hi}", f"{r.min_2dp} to {r.max_2dp}")

# ---------------- Check 2 ----------------
c2 = []
for p in pw:
    d = pw[p]
    for metric in ("spearman", "kappa"):
        for ds in d.dataset.unique():
            for m in ALL6:
                if m == "mistral": continue
                vals = {}
                for o in ALL6:
                    if o == m: continue
                    r = d[(d.dataset == ds) & (d.pair == frozenset((m, o)))].iloc[0]
                    vals[o] = r[metric]
                low = min(vals.values())
                lows = [o for o, v in vals.items() if v == low]
                is_low = "mistral" in lows
                c2.append(dict(prompt=p, metric=metric, dataset=ds, model=LAB[m],
                               mistral_value=vals["mistral"], lowest_value=low,
                               lowest_model="/".join(LAB[o] for o in lows),
                               mistral_is_lowest=is_low, tie=len(lows) > 1))
c2 = pd.DataFrame(c2); c2.to_csv(HERE / "check2_mistral_lowest.csv", index=False)
exc = c2[~c2.mistral_is_lowest]
exc.to_csv(HERE / "check2_mistral_exceptions.csv", index=False)
def excs(p, m):
    e = exc[(exc.prompt == p) & (exc.metric == m)]
    return "; ".join(f"{r.dataset}:{r.model}" for r in e.itertuples()) or "none"
rec(2, "default spearman exceptions", "popquorn:ChatGPT; popquorn:Gem-3.5", excs("default", "spearman"))
rec(2, "invariance spearman exceptions", "none", excs("invariance", "spearman"))
rec(2, "default kappa exceptions (no expectation)", None, excs("default", "kappa"))
rec(2, "invariance kappa exceptions (no expectation)", None, excs("invariance", "kappa"))

# ---------------- Check 3 ----------------
c3 = []
for p in pw:
    d = pw[p]
    for n in NEW:
        for ds in d.dataset.unique():
            v = {o: d[(d.dataset == ds) & (d.pair == frozenset((n, o)))].iloc[0].spearman for o in OLD}
            top = max(v.values()); w = [o for o in OLD if v[o] == top]
            c3.append(dict(prompt=p, newer=LAB[n], dataset=ds, closest="/".join(LAB[o] for o in w),
                           tie=len(w) > 1, spearman=top,
                           **{f"sp_{LAB[o]}": v[o] for o in OLD}))
c3 = pd.DataFrame(c3); c3.to_csv(HERE / "check3_closest_original.csv", index=False)
for n in NEW:
    k = c3[(c3.newer == LAB[n])]
    rec(3, f"{LAB[n]}: DeepSeek closest (of 8 prompt x dataset cases)",
        "8 of 8" if n == "gemini35lite" else "5 of 8", f"{int((k.closest == 'DeepSeek').sum())} of {len(k)}")
rec(3, "ties anywhere", None, int(c3.tie.sum()))

# ---------------- Check 4 ----------------
SUP["model_key"] = SUP.model.map(INV)
SUP["cell"] = list(zip(SUP.dataset, SUP.characteristic, SUP.group))
AL = SUP[SUP.sign == "alignment"]
def cells(p, m, df=AL): return set(df[(df.prompt == p) & (df.model_key == m)].cell)
c4 = []
for p in ("default", "invariance"):
    oldany = set().union(*[cells(p, m) for m in OLD])
    tot_in, tot = 0, 0
    for n in NEW:
        c = cells(p, n); k = len(c & oldany); tot_in += k; tot += len(c)
        c4.append(dict(check="4a", prompt=p, model=LAB[n], count=k, of=len(c),
                       detail="in a group where any original model also aligns"))
    rec("4a", f"{p} newer alignments in a group where any original also aligns",
        {"default": "8 of 10", "invariance": "11 of 13"}[p], f"{tot_in} of {tot}")
    for fam_old, fam_new in (("chatgpt", "gpt54mini"), ("gemini", "gemini35lite")):
        co, cn = cells(p, fam_old), cells(p, fam_new)
        c4.append(dict(check="4b", prompt=p, model=LAB[fam_new], count=len(cn & co), of=len(cn),
                       detail=f"newer alignments also aligned for {LAB[fam_old]}"))
        c4.append(dict(check="4b", prompt=p, model=LAB[fam_old], count=len(cn & co), of=len(co),
                       detail=f"older alignments also aligned for {LAB[fam_new]}"))
    exp_old = {("default","chatgpt"):"3 of 6",("default","gemini"):"4 of 6",
               ("invariance","chatgpt"):"4 of 9",("invariance","gemini"):"5 of 7"}
    for fo, fn in (("chatgpt", "gpt54mini"), ("gemini", "gemini35lite")):
        co, cn = cells(p, fo), cells(p, fn)
        rec("4b", f"{p} {LAB[fo]} alignments also held by {LAB[fn]}", exp_old[(p, fo)], f"{len(co & cn)} of {len(co)}")
        c4.append(dict(check="4b-extra", prompt=p, model=LAB[fn], count=len(cn & co), of=len(cn),
                       detail=f"{LAB[fn]} alignments also held by {LAB[fo]} (no expectation)"))
    others = set().union(*[cells(p, m) for m in ALL6 if m != "mistral"])
    cm = cells(p, "mistral"); k = len(cm & others)
    c4.append(dict(check="4c", prompt=p, model="Mistral", count=k, of=len(cm),
                   detail="alignments in a group where another model also aligns"))
    rec("4c", f"{p} Mistral alignments shared with another model", {"default": "5 of 6", "invariance": "8 of 9"}[p], f"{k} of {len(cm)}")
    # 4d
    per_cell = AL[AL.prompt == p].groupby("cell").model.apply(lambda s: sorted(set(s)))
    for cell, ms in per_cell.items():
        if len(ms) >= 5:
            c4.append(dict(check="4d", prompt=p, model="/".join(ms), count=len(ms), of=6,
                           detail="|".join(cell)))
    n5 = sum(len(ms) >= 5 for ms in per_cell)
    rec("4d", f"{p} groups aligned with 5 or 6 models (no expectation)", None, n5)
# 4e
for label, ms, exp in (("original four", OLD, "16 of 23"), ("newer two", NEW, "7 of 10")):
    d_all = sum(len(cells("default", m)) for m in ms)
    kept = sum(len(cells("default", m) & cells("invariance", m)) for m in ms)
    rec("4e", f"{label}: default alignments still alignments under invariance", exp, f"{kept} of {d_all}")
for m in ALL6:
    d_, i_ = cells("default", m), cells("invariance", m)
    c4.append(dict(check="4e", prompt="default->invariance", model=LAB[m], count=len(d_ & i_), of=len(d_),
                   detail="default alignments retained under invariance"))
# misalignment sensitivity: include it in any count?
c4 = pd.DataFrame(c4); c4.to_csv(HERE / "check4_alignments.csv", index=False)
mis = SUP[SUP.sign != "alignment"]
rec("4-note", "supported cells that are misalignments (excluded from all counts above)", None,
    "; ".join(f"{r.prompt}:{r.model}:{r.dataset}/{r.characteristic}/{r.group}" for r in mis.itertuples()))

S = pd.DataFrame(rows); S.to_csv(HERE / "summary_expected_vs_computed.csv", index=False)
pd.set_option("display.width", 250); pd.set_option("display.max_colwidth", 90); pd.set_option("display.max_rows", 500)
print(S.to_string(index=False))
print("\nCHECK 1 (all rows)"); print(c1[["prompt","group","metric","datasets","min","max","min_at","max_at"]].to_string(index=False))
print("\nCHECK 2 exceptions"); print(exc.to_string(index=False))
print("\nCHECK 3"); print(c3.to_string(index=False))
print("\nCHECK 4"); print(c4.to_string(index=False))
