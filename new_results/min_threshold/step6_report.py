"""Writes the tables of summary.md from the csv files of steps 1-5. Run after step2_5_alignment.py."""
from pathlib import Path
import pandas as pd

here = Path(__file__).resolve().parent
g, cov = pd.read_csv(here / "groups.csv"), pd.read_csv(here / "step2_label_coverage.csv")
bg, ch = pd.read_csv(here / "step3_kappa_by_setting.csv"), pd.read_csv(here / "step4_changes_vs_10.csv")
pol = pd.read_csv(here / "polarizers.csv", dtype={"item_id": str})
width = pd.read_csv(here / "step5_n_and_width.csv")
NAMES = {"attitudes": "Attitudes", "popquorn": "POPQUORN", "mhs": "MHS", "kumar": "Kumar"}
HEAD = {"politics": "politics", "ideology": "politics"}


def md(df):
    cols = list(df.columns)
    return "\n".join(["| " + " | ".join(map(str, cols)) + " |", "|" + "---|" * len(cols)] + ["| " + " | ".join(map(str, r)) + " |" for r in df.itertuples(index=False)])


def removed_text(part):
    parts = [f"{d}: " + ", ".join(f"{r.group} ({int(r.polarizers_at_start)})" for r in x[x.removed].itertuples()) for d, x in part.groupby("dimension", sort=False) if x.removed.any()]
    return "; ".join(parts) or "none"


L = ["# Minimum number of polarizers per group: 5, 10, 15, 20", "",
     "Everything is computed from saved results (no model was queried). Polarizers = text x characteristic rows, as in the paper. 'Supported' = the 95% range of the "
     "bootstrap (1,000 resamples, seed 42) excludes 0. A setting is **partial** when some of its polarizers have no saved labels (they are left out of the kappas). "
     "The persona prompt can only be evaluated for groups that were asked as a persona, so newly compared groups have no persona kappa.", ""]
for name in ["attitudes", "popquorn", "mhs", "kumar"]:
    rows = []
    for m in [5, 10, 15, 20]:
        part = g[(g.dataset == name) & (g.minimum == m)]
        c = cov[(cov.dataset == name) & (cov.minimum == m)].iloc[0]
        s = lambda p: int(bg[(bg.dataset == name) & (bg.minimum == m) & (bg.prompt_name == p)].supported.sum())
        def delta(p):
            if m == 10:
                return "(reference)"
            d = ch[(ch.dataset == name) & (ch.minimum == m) & (ch.prompt == p)]
            return f"{(d.status == 'stays').sum()} stay, {(d.status == 'lost').sum()} lost, {(d.status == 'new').sum()} new"
        kept = int((~part.removed).sum())
        thin = "; {} characteristic(s) end with every group still below the minimum (nothing removed there, as in the paper)".format(part[part.still_thin].dimension.nunique()) if part.still_thin.any() else ""
        rows.append({"minimum": m, "groups kept (total over characteristics)": kept, "groups removed (polarizers at start)": removed_text(part) + thin,
                     "polarizers": int(c.polarizer_rows), "with default labels": f"{int(c.rows_with_default_labels)} ({c.row_coverage_pct}%)",
                     "persona cells with labels": f"{c.persona_coverage_pct}%", "partial": ("sample of 342 rows, as in the paper (same at every setting)" if name == "kumar" else ("yes" if c.row_coverage_pct < 100 else "no")),
                     "supported, default": s("default"), "default vs 10": delta("default"), "supported, persona": s("persona"), "persona vs 10": delta("persona")})
    L += [f"## {NAMES[name]}", "", md(pd.DataFrame(rows)), ""]
    per = []
    for m in [5, 10, 15, 20]:
        part = g[(g.dataset == name) & (g.minimum == m)]
        for d, x in part.groupby("dimension", sort=False):
            n = int(((pol.dataset == name) & (pol.minimum == m) & (pol.dimension == d)).sum())
            per.append({"characteristic": HEAD.get(d, d), "minimum": m, "groups kept": int((~x.removed).sum()), "polarizers": n})
    t = pd.DataFrame(per).pivot(index="characteristic", columns="minimum", values=["groups kept", "polarizers"])
    t.columns = [f"{a}, min {b}" for a, b in t.columns]
    L += [f"Groups kept and polarizers per characteristic ({NAMES[name]}):", "", md(t.reset_index()), ""]

L += ["## Headline results", "", "Supported default alignments of the headline characteristics (model-group cells, out of 4 models x groups):", ""]
rows = []
for name, dim in [("popquorn", "occupation"), ("kumar", "politics"), ("kumar", "race"), ("kumar", "age")]:
    r = {"dataset": NAMES[name], "characteristic": dim}
    for m in [5, 10, 15, 20]:
        x = bg[(bg.dataset == name) & (bg.characteristic == dim) & (bg.minimum == m) & (bg.prompt_name == "default")]
        r[f"min {m}"] = f"{int(x.supported.sum())} of {len(x)}"
    rows.append(r)
L += [md(pd.DataFrame(rows)), "", "POPQUORN occupation, Employed (default prompt):", ""]
x = bg[(bg.dataset == "popquorn") & (bg.characteristic == "occupation") & (bg.group == "Employed") & (bg.prompt_name == "default")]
x = x.assign(cell=x.model, res=[f"{k:.2f} [{a:.2f}, {b:.2f}]{'' if s else ' (not supported)'}" for k, a, b, s in zip(x.kappa, x.ci_low, x.ci_high, x.supported)],
             n=x.n_texts.astype(str))
L += [md(x.pivot(index="cell", columns="minimum", values="res").reset_index()), "", "Polarizers (n) of the Employed group: " + ", ".join(f"min {m}: {int(x[x.minimum == m].n_texts.iloc[0])}" for m in [5, 10, 15, 20]), ""]

L += ["## Supported alignments that are lost or new compared with minimum 10", ""]
d = ch[ch.status != "stays"].copy()
d["kappa (range) at 10"] = d.kappa_at_10.astype(str) + " " + d.range_at_10
d["kappa (range) at minimum"] = d.kappa_at_minimum.astype(str) + " " + d.range_at_minimum
d["dataset"] = d.dataset.map(NAMES)
L += [md(d[["prompt", "minimum", "status", "dataset", "model", "characteristic", "group", "n_at_10", "kappa (range) at 10", "n_at_minimum", "kappa (range) at minimum"]]), "",
      "All other supported alignments of minimum 10 stay supported at every setting (full list: `step4_changes_vs_10.csv`).", ""]

L += ["## Justification data: polarizers n of a group and width of its 95% range", "",
      "Every model x group cell at minimum 10 (files `step5_n_and_width_per_cell.csv`); the minimum-5 block adds the groups with 5-9 polarizers (partial for POPQUORN, MHS and Attitudes, see coverage).", ""]
w = width.rename(columns={"count": "cells", "median": "median width", "min": "min width", "max": "max width"}).round(3)
L += [md(w), ""]
ex = []
for m in [10, 5]:
    for p in ["default", "persona"]:
        part = bg[(bg.minimum == m) & (bg.prompt_name == p) & bg.width.notna() & (~bg.constant_model)].copy()
        part["n bin"] = pd.cut(part.n_texts, [-1, 9, 19, 49, 10**9], labels=["n < 10", "10-19", "20-49", "50 or more"])
        t = part.groupby("n bin", observed=False).width.agg(["count", "median"]).round(3).reset_index()
        t.insert(0, "prompt", p); t.insert(0, "minimum", m)
        ex.append(t)
L += ["Same, leaving out the cells in which the model gives one label to every text (kappa 0 with a range of width 0 by construction):", "", md(pd.concat(ex).rename(columns={"count": "cells", "median": "median width"})), ""]
L += ["## Summary", "",
"- **Baseline reproduced.** Minimum 10 gives the groups removed in the paper (center in Attitudes; Asian, gen z, Homemaker in POPQUORN; gen z in MHS; none in Kumar), 51 / 183 / 105 / 6,090 polarizers, and the saved kappas and 95% ranges exactly (176 cells per prompt; 23 supported by default, 31 with the persona prompt).",
"- **Kumar does not change.** Its smallest group has 83 polarizers (Asian, race), above 20, so the polarizers, the groups and the 342 labelled rows are identical at 5, 10, 15 and 20. Its 17 default and 20 persona supported alignments stay at every setting, and so do politics, race and age.",
"- **Attitudes and MHS: nothing is supported at any setting by default** (Attitudes has 1 supported persona cell at every setting). What changes is the set of polarizers (Attitudes 56 / 51 / 51 / 56; MHS 110 / 105 / 93 / 93). At 20 every Attitudes group is below the minimum, so nothing is removed and the center group stays.",
"- **POPQUORN is the only dataset where the result moves.** Default supported alignments: 5 / 6 / 6 / 6 for minimum 5 / 10 / 15 / 20. Minimum 15 changes none of them. Minimum 5 loses ChatGPT age millennial (the range [0.0083, 0.369] becomes [-0.024, 0.398]; keeping gen z with 7 polarizers changes the polarizers of age from 55 to 40). Minimum 20 loses ChatGPT occupation Employed (the range [0.0482, 0.531] becomes [0.00, 0.687], touching 0) and gains ChatGPT education College degree.",
"- **Employed in POPQUORN** is supported for all four models at 5, 10 and 15 and for three of four at 20 (n = 52 / 52 / 35 / 26). Its kappas stay positive (0.26-0.48 at 10, 0.37-0.49 at 20); the ranges get wider as n falls.",
"- **Coverage.** Minimum 10 is 100% labelled in the three small datasets. The other settings are partial: POPQUORN 94.9% / 97.6% / 73.8% of polarizers at 5 / 15 / 20, MHS 95.5% / 98.9% / 98.9%, Attitudes 89.3% at 5 and 20. Texts that became polarizers were never labelled, and a group that was removed at 10 has no persona answers, so the persona prompt cannot give a kappa for a newly compared group (no persona alignment can be 'new'). Kumar is a 342-row sample at every setting, as in the paper.",
"- **Width of the 95% range (minimum 10).** Median width 1.00 for groups with n < 10, 0.79 for 10-19, 0.26 for 20-49 and 0.49 for 50 or more (default prompt). The order for 20-49 and 50 or more is reversed because 5 cells with a constant model label (width 0 by construction) sit in the 20-49 bin; without them it is 0.33 and 0.49. Groups with fewer than 20 polarizers have a median width of 0.8 or more (a kappa range that is almost as wide as one unit), so they say little; from about 20 polarizers the median is 0.3-0.5. The Kumar groups keep a width of about 0.5 at any size because only 342 rows were labelled.",
"- **Not computable.** The persona kappa of groups added at a lower minimum (no persona answers), and kappas of the polarizers without saved labels (left out, flagged partial). No API call was needed or made.",
""]
(here / "summary.md").write_text("\n".join(L), encoding="utf-8")
print("written")
