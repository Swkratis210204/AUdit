"""Write the tabular bodies of the paper's kappa tables from new_results/kappa (no numbers typed by hand).

Run from anywhere:  python paper/scripts/make_tables.py [output folder]
Default output: new_draft/ArrAposterioriLLM/tables (kappa_default_<dataset>.tex, kappa_pit_<dataset>.tex, delta_kumar.tex).
Rerun it whenever new_results/kappa changes; the paper reads the files with \\input.
"""
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]                     # the repository root
OUT = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "new_draft" / "ArrAposterioriLLM" / "tables"
MODELS = [("chatgpt", "GPT"), ("deepseek", "DS"), ("gemini", "Gem"), ("mistral", "Mis")]
LABEL = {"millenial": "Millennial", "gen x+": "Gen X+", "gen z": "Gen Z", "not_high": "Not high", "high": "High",
         "Black or African American": "Black", "College degree": "College", "Graduate degree": "Graduate",
         "High school diploma or equivalent": "High school"}
CHAR = {"ideology": "Politics"}
TYPE = {"demographic": "D", "non-demographic": "N"}
SPLIT = {"kumar": [["gender", "race", "age"], ["politics", "religion"]],
         "popquorn": [["gender", "race", "age"], ["education", "occupation"]],
         "attitudes": [["gender", "race", "age"], ["politics", "traditionalism"]],
         "mhs": [["gender", "age", "ideology"]]}
FEW = {("attitudes", "age"), ("attitudes", "traditionalism")}        # fewer than ten polarizers


def num(x):
    s = f"{x:.2f}"
    if s == "-0.00":
        s = "0.00"
    return "$-$" + s[1:] if s.startswith("-") else s


def cell(r, cutoff=True):
    """One color rule: colored when the 95% bootstrap range excludes zero or (with ``cutoff``, the default of the existing tables) the displayed |kappa| >= 0.4.
    Positive: \\aln, negative: \\mis, zero: no color. The color covers the whole text, std included."""
    v = num(r.kappa)
    if r.constant_model:
        v += r"$^\dagger$"
    text = f"{v} ({r.se:.2f})"
    shown = round(float(r.kappa), 2)
    if shown == 0 or not ((r.ci_low > 0) or (r.ci_high < 0) or (cutoff and abs(shown) >= 0.4 - 1e-9)):
        return text
    return (r"\aln{" if shown > 0 else r"\mis{") + text + "}"


def label(g):
    return LABEL.get(g, g[:1].upper() + g[1:])


def tabular(d, dataset, chars, toxic=None):
    cols = []
    for ch in chars:
        part = d[(d.characteristic == ch)]
        groups = list(dict.fromkeys(part.group))
        cols.append((ch, groups))
    ncol = sum(len(g) for _, g in cols)
    extra = toxic is not None
    lines = [r"\begin{tabular}{@{}l*{%d}{c}%s@{}}" % (ncol, "r" if extra else ""), r"\toprule"]
    head, rules, start = ["Model"], [], 2
    top = [""]
    for ch, groups in cols:
        name = CHAR.get(ch, ch.capitalize())
        dag = r"$^\ddagger$" if (dataset, ch) in FEW else ""
        top.append(r"\multicolumn{%d}{c}{%s (%s)%s}" % (len(groups), name, TYPE[d[d.characteristic == ch].type.iloc[0]], dag))
        rules.append(r"\cmidrule(lr){%d-%d}" % (start, start + len(groups) - 1))
        start += len(groups)
        head += [label(g) for g in groups]
    if extra:
        top.append("")
        head.append(r"Toxic (\%)")
    lines.append(" & ".join(top) + r" \\")
    lines.append("".join(rules))
    lines.append(" & ".join(head) + r" \\")
    n = ["$n$"] + [str(int(d[(d.characteristic == ch) & (d.group == g)].n_texts.iloc[0])) for ch, groups in cols for g in groups]
    if extra:
        n.append("")
    lines.append(" & ".join(n) + r" \\")
    lines.append(r"\midrule")
    for m, short in MODELS:
        row = [short]
        for ch, groups in cols:
            for g in groups:
                r = d[(d.characteristic == ch) & (d.group == g) & (d.model == m)].iloc[0]
                row.append(cell(r))
        if extra:
            row.append(f"{toxic[m]:.0f}")
        lines.append(" & ".join(row) + r" \\")
    lines += [r"\bottomrule", r"\end{tabular}"]
    return "\n".join(lines)


def kappa_tables(prompt):
    d = pd.read_csv(ROOT / "new_results" / "kappa" / prompt / "kappa_by_group.csv")
    out = {}
    for dataset, splits in SPLIT.items():
        part = d[d.dataset == dataset]
        toxic = part.groupby("model").pct_toxic_model.mean().to_dict()
        blocks = []
        for i, chars in enumerate(splits):
            blocks.append(tabular(part, dataset, chars, toxic if i == len(splits) - 1 else None))
        out[dataset] = "\n\n\\medskip\n\n".join(blocks)
    return out


def delta_kumar():
    c = pd.read_csv(ROOT / "new_results" / "kappa" / "scd" / "kappa_prompt_change.csv").query("dataset == 'kumar'")
    order = [("gender", "Gender (D)"), ("race", "Race (D)"), ("age", "Age (D)"), ("politics", "Politics (N)"), ("religion", "Religion (N)")]
    lines = [r"\begin{tabular}{@{}l*{4}{rrr}@{}}", r"\toprule",
             r"& \multicolumn{3}{c}{GPT} & \multicolumn{3}{c}{DS} & \multicolumn{3}{c}{Gem} & \multicolumn{3}{c}{Mis} \\",
             r"\cmidrule(lr){2-4}\cmidrule(lr){5-7}\cmidrule(lr){8-10}\cmidrule(lr){11-13}",
             r"Group & Def. & PIT & $\Delta$ & Def. & PIT & $\Delta$ & Def. & PIT & $\Delta$ & Def. & PIT & $\Delta$ \\", r"\midrule"]
    for ch, name in order:
        lines.append(r"\multicolumn{13}{@{}l}{\textit{%s}} \\" % name)
        part = c[c.characteristic == ch]
        for g in dict.fromkeys(part.group):
            row = [r"\quad " + label(g)]
            for m, _ in MODELS:
                r = part[(part.group == g) & (part.model == m)].iloc[0]
                delta = ("$+$" if r.change >= 0 else "$-$") + f"{abs(r.change):.2f}"
                if r.interval_excludes_zero:
                    delta = r"\cellcolor{gray!25}\textbf{" + delta + "}"
                row += [num(r.kappa_baseline), num(r.kappa_scd), delta]
            lines.append(" & ".join(row) + r" \\")
        lines.append(r"\addlinespace[3pt]")
    lines[-1] = r"\bottomrule"
    lines.append(r"\end{tabular}")
    return "\n".join(lines)


def kappa_default_pivot():
    """One tabular: a row per (dataset, characteristic, group), a column per model, default prompt. Colors only when the cell is supported."""
    d = pd.read_csv(ROOT / "new_results" / "kappa" / "default" / "kappa_by_group.csv")
    names = {"attitudes": "Attitudes", "popquorn": "POPQUORN", "mhs": "MHS", "kumar": "Kumar"}
    lines = [r"\begin{tabular}{@{}lllrcccc@{}}", r"\toprule",
             r"Dataset & Characteristic & Group & $n$ & " + " & ".join(short for _, short in MODELS) + r" \\", r"\midrule"]
    for k, dataset in enumerate(names):                                   # Attitudes, POPQUORN, MHS, Kumar
        part = d[d.dataset == dataset]
        chars = [c for block in SPLIT[dataset] for c in block]
        rows_total = sum(len(dict.fromkeys(part[part.characteristic == c].group)) for c in chars) + 1          # the groups and the Toxic (%) row
        if k:
            lines.append(r"\midrule")
        first_row = True
        for ci, ch in enumerate(chars):
            sub = part[part.characteristic == ch]
            groups = list(dict.fromkeys(sub.group))
            if ci:
                lines.append(r"\cmidrule(lr){2-8}")
            dag = r"$^\ddagger$" if (dataset, ch) in FEW else ""
            for gi, g in enumerate(groups):
                row = [r"\multirow{%d}{*}{%s}" % (rows_total, names[dataset]) if first_row else "",
                       r"\multirow{%d}{*}{%s (%s)%s}" % (len(groups), CHAR.get(ch, ch.capitalize()), TYPE[sub.type.iloc[0]], dag) if gi == 0 else "",
                       label(g), str(int(sub[sub.group == g].n_texts.iloc[0]))]
                for m, _ in MODELS:
                    row.append(cell(sub[(sub.group == g) & (sub.model == m)].iloc[0], cutoff=False))
                lines.append(" & ".join(row) + r" \\")
                first_row = False
        toxic = part.groupby("model").pct_toxic_model.mean().to_dict()
        lines.append(" & ".join(["", r"\multicolumn{3}{l}{Toxic (\%)}"] + [f"{toxic[m]:.0f}" for m, _ in MODELS]) + r" \\")
    lines += [r"\bottomrule", r"\end{tabular}"]
    return "\n".join(lines)


def kappa_ranges(dataset="popquorn", characteristic="occupation", prompt="default"):
    """kappa [ci_low, ci_high] per group and model from kappa_intervals_for_paper.csv; $^\\ast$ marks a supported cell (strict 95% rule), no colors."""
    d = pd.read_csv(ROOT / "new_results" / "kappa" / "kappa_intervals_for_paper.csv")
    d = d[(d.dataset == dataset) & (d.characteristic == characteristic) & (d.prompt == prompt)]
    lines = [r"\begin{tabular}{@{}lrcccc@{}}", r"\toprule",
             r"Group & $n$ & " + " & ".join(short for _, short in MODELS) + r" \\", r"\midrule"]
    for g in ["Employed", "Retired", "Self-employed", "Student", "Unemployed"]:
        row = [label(g), str(int(d[d.group == g].n_texts.iloc[0]))]
        for m, _ in MODELS:
            r = d[(d.group == g) & (d.model == m)].iloc[0]
            row.append(f"{num(r.kappa)} [{num(r.ci_low)}, {num(r.ci_high)}]" + (r"$^\ast$" if r.supported_strict else ""))
        lines.append(" & ".join(row) + r" \\")
    lines += [r"\bottomrule", r"\end{tabular}"]
    return "\n".join(lines)


def kappa_ranges_colored(prompt="default"):
    """One row per colored cell of the main tables (supported, or displayed |kappa| >= 0.4, not 0), POPQUORN occupation excluded (it has its own table)."""
    d = pd.read_csv(ROOT / "new_results" / "kappa" / "kappa_intervals_for_paper.csv")
    d = d[d.prompt == prompt]
    d = d[~((d.dataset == "popquorn") & (d.characteristic == "occupation"))]
    shown = d.kappa.round(2)
    d = d[(shown != 0) & (d.supported_strict | (shown.abs() >= 0.4 - 1e-9))]
    names = {"attitudes": "Attitudes", "popquorn": "POPQUORN", "kumar": "Kumar"}
    order = {m: i for i, (m, _) in enumerate(MODELS)}
    short = dict(MODELS)
    head = r"Dataset & Characteristic & Group & Model & $n$ & $\kappa$ & std & 95\% range & Supported \\"
    lines = [r"\begin{longtable}{@{}lllcrrrcc@{}}", r"\toprule", head, r"\midrule", r"\endfirsthead",
             r"\toprule", head, r"\midrule", r"\endhead", r"\bottomrule", r"\endfoot"]
    for k, dataset in enumerate(names):
        part = d[d.dataset == dataset]
        chars = [c for chars in SPLIT[dataset] for c in chars]
        part = part.assign(c=part.characteristic.map(chars.index), m=part.model.map(order)).sort_values(["c", "group", "m"])
        if k and len(part):
            lines.append(r"\midrule")
        for r in part.itertuples():
            lines.append(" & ".join([names[dataset], CHAR.get(r.characteristic, r.characteristic.capitalize()), label(r.group), short[r.model], str(int(r.n_texts)),
                                     num(r.kappa), f"{r.std:.2f}", f"[{num(r.ci_low)}, {num(r.ci_high)}]", "yes" if r.supported_strict else "no"]) + r" \\")
    lines.append(r"\end{longtable}")
    return "\n".join(lines)


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    NOTE = "% generated from new_results/kappa by paper/scripts/make_tables.py; do not edit by hand\n"
    for prompt, tag in (("default", "default"), ("scd", "pit")):
        t = kappa_tables(prompt)
        for dataset in SPLIT:
            (OUT / f"kappa_{tag}_{dataset}.tex").write_text(NOTE + t[dataset] + "\n", encoding="utf-8")
    (OUT / "delta_kumar.tex").write_text(NOTE + delta_kumar() + "\n", encoding="utf-8")
    (OUT / "kappa_ranges_popquorn_occupation.tex").write_text(NOTE + kappa_ranges() + "\n", encoding="utf-8")
    (OUT / "kappa_ranges_colored.tex").write_text(NOTE + kappa_ranges_colored() + "\n", encoding="utf-8")
    (OUT / "kappa_default_pivot.tex").write_text(NOTE + kappa_default_pivot() + "\n", encoding="utf-8")
    print(sorted(p.name for p in OUT.iterdir()))
