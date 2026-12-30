import sys, json
sys.dont_write_bytecode = True
from pathlib import Path
import pandas as pd
HERE = Path(__file__).resolve().parent
ids = pd.read_csv(HERE / "pilot_comment_ids.csv")["item_id"].astype(int)
calls = pd.read_csv(HERE / "api_calls_log.csv")
rows = []
for m in ["chatgpt", "deepseek", "gemini", "mistral"]:
    t = pd.read_csv(HERE / "detox" / "baseline" / f"{m}.csv")
    raw = [json.loads(l) for l in (HERE / "detox" / "baseline" / "raw" / f"{m}.raw.jsonl").read_text(encoding="utf-8").splitlines()]
    c = calls[calls.model == m]
    ok = [r for r in raw if r["status"] == "ok"]
    unreadable = sum(r["attempts"] - 1 for r in ok) + sum(r["attempts"] for r in raw if r["status"] != "ok")
    row = dict(model=m, comments_scored=len(t), toxic_pct=round(100 * (t.label == "toxic").mean(), 1))
    row.update({f"score_{s}": int((t.score == s).sum()) for s in range(1, 6)})
    row.update(unreadable_replies=unreadable, retries=sum(r["attempts"] - 1 for r in ok), api_errors=int((c.status == "error").sum()), calls=len(c))
    rows.append(row)
r = pd.DataFrame(rows); r.to_csv(HERE / "report_models.csv", index=False)
# dataset side
s = pd.read_csv(HERE.parent / "sample" / "sample.csv", usecols=["rev_id", "characteristic", "group_labels"])
s = s[s.rev_id.isin(ids)].copy()
s["labels"] = s.group_labels.map(lambda x: list(json.loads(x).values()))
out = []
for c, p in list(s.groupby("characteristic")) + [("all characteristics", s)]:
    lab = [v for l in p.labels for v in l]
    allciv = p.groupby("rev_id").labels.apply(lambda ls: all(v == "civil" for l in ls for v in l))
    out.append(dict(characteristic=c, comments=p.rev_id.nunique(), group_labels=len(lab), toxic_label_pct=round(100 * lab.count("toxic") / len(lab), 1),
                    comments_all_civil=int(allciv.sum()), comments_all_civil_pct=round(100 * allciv.mean(), 1)))
d = pd.DataFrame(out); d.to_csv(HERE / "report_dataset_side.csv", index=False)
pd.set_option("display.width", 200)
print(r.to_string(index=False)); print(); print(d.to_string(index=False)); print("\ntotal API calls:", len(calls))
