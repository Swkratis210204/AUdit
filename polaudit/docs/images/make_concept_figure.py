"""Draws concept_au.png: one text rated by 12 people, split by gender (every group is unimodal: the split is explained) and by age (the groups are still polarized: not explained).
The DFU values are computed by the package. Run:  py polaudit/docs/images/make_concept_figure.py"""
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

here = Path(__file__).resolve().parent
sys.path.insert(0, str(here.parents[1] / "src"))
from polaudit.unimodality import Unimodality

tool = Unimodality()
men, women = [1, 1, 2, 2, 1, 2], [4, 5, 4, 5, 4, 4]
ratings = men + women
gender = ["man"] * 6 + ["woman"] * 6
age = ["old", "old", "old", "young", "young", "young"] * 2          # every age group mixes men and women

def groups(labels):
    return {g: [r for r, x in zip(ratings, labels) if x == g] for g in dict.fromkeys(labels)}

panels = [("All 12 raters", {"": ratings}, "#555555")] + [(f"Split by gender", groups(gender), "#1f77b4"), (f"Split by age", groups(age), "#d95f02")]
fig = plt.figure(figsize=(12, 3.7))
outer = fig.add_gridspec(1, 3, width_ratios=[1, 2, 2], wspace=0.28)
for k, (title, parts, color) in enumerate(panels):
    inner = outer[k].subgridspec(1, len(parts), wspace=0.15)
    for j, (name, values) in enumerate(parts.items()):
        ax = fig.add_subplot(inner[j])
        counts = np.bincount(values, minlength=6)[1:]
        ax.bar(range(1, 6), counts, color=color, width=0.8)
        ax.set_xticks(range(1, 6)); ax.set_ylim(0, 4.6); ax.set_yticks([])
        for s in ("top", "right", "left"):
            ax.spines[s].set_visible(False)
        dfu = tool.dfu(values)
        verdict = "polarized" if dfu > 0 else "one peak"
        ax.set_title((f"{name}\n" if name else "") + f"DFU {dfu:.2f}: {verdict}", fontsize=9)
        if j == 0 and k == 0:
            ax.set_xlabel("toxicity rating (1-5)", fontsize=8)
    fig.text(outer[k].get_position(fig).x0 + outer[k].get_position(fig).width / 2, 0.92, title, ha="center", fontsize=11, fontweight="bold")
fig.text(0.5, 0.03, "Gender: each group has one peak, so gender explains the disagreement (the text is attributed to gender, AU).\n"
         "Age: each group is still polarized, so age does not explain it.", ha="center", fontsize=9)
fig.subplots_adjust(top=0.72, bottom=0.27, left=0.03, right=0.99)
fig.savefig(here / "concept_au.png", dpi=160)
print("saved")
