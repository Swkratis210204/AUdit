"""Part 1: the Detox sample for AUdit (no API call). Same polarizers, groups and labels as detox_check (table4_labels_per_polarizer_*.csv, written by run_check.py);
per characteristic, polaudit.sampling.minimal_cover (as for Kumar) draws, with a fixed seed, the fewest polarizers in which every group has at least K polarizers."""
import sys, json
sys.dont_write_bytecode = True
from pathlib import Path
import numpy as np
import pandas as pd
HERE = Path(__file__).resolve().parent
CHECK = HERE.parent
sys.path.insert(0, str(CHECK))
from common import DATA, MAPPINGS, ROOT          # noqa: E402  (also puts polaudit/src on the path)
from polaudit.sampling import minimal_cover      # noqa: E402
SEED, K = 0, 50

def clean_text(s: str) -> str:
    return s.replace("NEWLINE_TOKEN", " ").replace("TAB_TOKEN", " ").replace("`", '"')

parts, summary, per_group = [], [], []
for c in MAPPINGS:
    t = pd.read_csv(CHECK / f"table4_labels_per_polarizer_{c}.csv")
    lab_cols = [x for x in t.columns if x.startswith("label_")]
    groups = [x[len("label_"):] for x in lab_cols]
    labels = t[lab_cols].astype(object).where(t[lab_cols].notna(), None)
    t["kept_groups"] = [tuple(g for g, v in zip(groups, row) if v is not None) for row in labels.itertuples(index=False)]
    t["group_labels"] = [json.dumps({g: v for g, v in zip(groups, row) if v is not None}, ensure_ascii=False) for row in labels.itertuples(index=False)]
    sample = minimal_cover(t[["item_id", "kept_groups", "group_labels"]], k=K, seed=SEED, groups_column="kept_groups")
    sample = sample.assign(characteristic=c, groups="|".join(groups))
    sample["groups"] = sample.kept_groups.map("|".join)
    counts = {g: sum(g in kg for kg in sample.kept_groups) for g in groups}
    assert min(counts.values()) >= K, counts
    avail = {g: sum(g in kg for kg in t.kept_groups) for g in groups}
    summary.append(dict(characteristic=c, polarizers_available=len(t), sample_size=len(sample), seed=SEED, k=K))
    per_group += [dict(characteristic=c, group=g, polarizers_in_sample=counts[g], polarizers_available=avail[g]) for g in groups]
    parts.append(sample[["item_id", "characteristic", "groups", "group_labels"]])
s = pd.concat(parts, ignore_index=True).rename(columns={"item_id": "rev_id"})
s["rev_id"] = s.rev_id.astype(float).astype(int)
com = pd.read_csv(DATA / "toxicity_annotated_comments.tsv", sep="\t", usecols=["rev_id", "comment"])
com["rev_id"] = com.rev_id.astype(float).astype(int)
assert com.rev_id.is_unique
s = s.merge(com.rename(columns={"comment": "text_original"}), on="rev_id", how="left", validate="m:1")
assert s.text_original.notna().all()
s["text_clean"] = s.text_original.map(clean_text)
s = s[["rev_id", "characteristic", "groups", "group_labels", "text_clean", "text_original"]]
s.to_csv(HERE / "sample.csv", index=False, encoding="utf-8")
json.dump({"seed": SEED, "k_polarizers_per_group": K, "method": "polaudit.sampling.minimal_cover per characteristic",
           "source": "detox_check/table4_labels_per_polarizer_*.csv", "text_cleaning": "NEWLINE_TOKEN and TAB_TOKEN -> space, backtick -> double quote, nothing truncated"},
          open(HERE / "sample_settings.json", "w"), indent=2)
distinct = s.drop_duplicates("rev_id")
pd.set_option("display.width", 200)
sm = pd.DataFrame(summary); sm.loc[len(sm)] = ["all (distinct comments)", np.nan, len(distinct), SEED, K]
sm.to_csv(HERE / "sample_summary.csv", index=False); print(sm.to_string(index=False))
pg = pd.DataFrame(per_group); pg.to_csv(HERE / "sample_polarizers_per_group.csv", index=False); print(); print(pg.to_string(index=False))
wc = distinct.text_clean.str.split().map(len)
wcs = pd.DataFrame([dict(comments=len(distinct), median=float(wc.median()), p95=float(np.percentile(wc, 95)), maximum=int(wc.max()))])
wcs.to_csv(HERE / "sample_word_counts.csv", index=False); print(); print(wcs.to_string(index=False))
print(f"\nrows in sample.csv {len(s)}; comments in more than one characteristic: {int((s.groupby('rev_id').size() > 1).sum() and s.groupby('rev_id').size().gt(1).sum())}")
