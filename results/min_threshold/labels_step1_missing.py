"""Part 1 of the labelling follow-up: every polarizer text without saved default-prompt labels from all four models, per dataset and setting. No API call.
Output: missing_polarizers.csv (dataset, minimum, dimension, item_id), missing_texts.csv (dataset, item_id, text: each missing text once), missing_counts.csv"""
import pickle, sys, tempfile
from pathlib import Path
import pandas as pd

here = Path(__file__).resolve().parent
root = here.parents[1]
sys.path.insert(0, str(root / "polaudit" / "src"))
from polaudit.kappa_groups import MODELS

RESULTS = root / "new_results"
cache = Path(tempfile.gettempdir()) / "polaudit_cache"
pol = pd.read_csv(here / "polarizers.csv", dtype={"item_id": str})
given = pd.read_csv(RESULTS / "aposteriori_for_models.csv", dtype={"item_id": str})
rows, texts, counts, same = [], [], [], []
for name in ["attitudes", "popquorn", "mhs", "kumar"]:
    with open(cache / f"{name}_result_slim.pkl", "rb") as f:
        _, result = pickle.load(f)
    clean = result.clean.drop_duplicates("item_id").assign(item_id=lambda t: t.item_id.astype(str)).set_index("item_id")["text"]
    have = set.intersection(*({str(i) for i in pd.read_csv(RESULTS / name / "baseline" / f"{m}.csv", dtype={"item_id": str})["item_id"]} for m in MODELS))
    # the texts sent in the original runs must be the texts of the clean table
    sent = given[given.dataset == name].drop_duplicates("item_id").set_index("item_id")["text"]
    same.append({"dataset": name, "texts_sent_before": len(sent), "identical_to_clean_table": int((sent == clean.reindex(sent.index)).sum())})
    for m in [5, 10, 15, 20]:
        part = pol[(pol.dataset == name) & (pol.minimum == m)]
        miss = part[~part.item_id.isin(have)]
        counts.append({"dataset": name, "minimum": m, "polarizer_rows": len(part), "rows_without_labels": len(miss), "distinct_texts_without_labels": miss.item_id.nunique()})
        rows += [{"dataset": name, "minimum": m, "dimension": r.dimension, "item_id": r.item_id} for r in miss.itertuples()]
    ids = pd.Series(sorted({r["item_id"] for r in rows if r["dataset"] == name}, key=str))
    ids = ids[~ids.isin(have)]
    texts += [{"dataset": name, "item_id": i, "text": clean.loc[i]} for i in ids]
pd.DataFrame(rows).to_csv(here / "missing_polarizers.csv", index=False)
t = pd.DataFrame(texts); t.to_csv(here / "missing_texts.csv", index=False)
c = pd.DataFrame(counts); c.to_csv(here / "missing_counts.csv", index=False)
print(pd.DataFrame(same).to_string(index=False)); print(c.to_string(index=False)); print(t.groupby("dataset").size())
