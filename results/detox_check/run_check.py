"""Tables 1-4 of the Wikipedia Detox feasibility check (reads the TSV files, reuses polaudit unchanged)."""
import sys, time, pickle
sys.dont_write_bytecode = True
sys.path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parent))
from common import *                                   # noqa: E402,F403
from polaudit.pipeline import run_dataset, make_tool   # noqa: E402

t0 = time.time()
df = load_long()
CACHE.mkdir(parents=True, exist_ok=True)
pd.set_option("display.width", 220); pd.set_option("display.max_rows", 200)
def save(name, table, index=False):
    table.to_csv(OUT / f"{name}.csv", index=index); print(f"\n== {name}"); print(table.to_string(index=index))

# ---------------- 1. dataset statistics
comments_all = pd.read_csv(DATA / "toxicity_annotated_comments.tsv", sep="\t", usecols=["rev_id", "ns", "sample", "split"])
workers_all = pd.read_csv(DATA / "toxicity_annotations.tsv", sep="\t", usecols=["worker_id"]).worker_id.unique()
dem = pd.read_csv(DATA / "toxicity_worker_demographics.tsv", sep="\t")
per_comment = df.groupby("item_id").size()
n_ann_dem = int(pd.Series(workers_all).isin(dem.worker_id).sum())
stats = pd.DataFrame([
    ("comments in the comments file", len(comments_all)), ("comments with at least one rating", df.item_id.nunique()),
    ("annotators who rated", len(workers_all)), ("... with demographics", n_ann_dem), ("... without demographics", len(workers_all) - n_ann_dem),
    ("ratings", len(df)), ("ratings by annotators with demographics", int(df.has_demographics.sum())),
    ("ratings per comment: min", int(per_comment.min())), ("ratings per comment: median", float(per_comment.median())), ("ratings per comment: max", int(per_comment.max())),
    ("comments with at least 4 ratings", int((per_comment >= 4).sum())),
    ("toxic ratings (toxicity_score < 0), %", round(100 * (df.toxicity_score < 0).mean(), 2)),
], columns=["statistic", "value"])
save("table1a_dataset_statistics", stats)
shares = (df.groupby("rating").size() / len(df) * 100).round(2).rename("share of ratings %").reset_index()
shares.insert(1, "toxicity_score", 3 - shares.rating); shares["ratings"] = df.groupby("rating").size().values
save("table1b_rating_shares", shares)
rows = []
for c, (col, mp) in MAPPINGS.items():
    g = df[col].map(mp)
    ann = df.assign(group=g).dropna(subset=["group"]).groupby("group").agg(annotators=("worker_id", "nunique"), ratings=("rating", "size"),
                                                                           toxic_pct=("toxicity_score", lambda s: round(100 * (s < 0).mean(), 2)))
    for gr, r in ann.iterrows():
        rows.append((c, gr, int(r.annotators), int(r.ratings), r.toxic_pct))
    excl = df[g.isna() & df.has_demographics]
    rows.append((c, "(excluded: value not in the groups)", int(excl.worker_id.nunique()), len(excl), np.nan))
    rows.append((c, "(excluded: no demographics at all)", int(df[~df.has_demographics].worker_id.nunique()), int((~df.has_demographics).sum()), np.nan))
save("table1c_groups", pd.DataFrame(rows, columns=["characteristic", "group", "annotators", "ratings", "toxic ratings %"]))
com_stats = comments_all.groupby(["ns", "sample"]).size().rename("comments").reset_index()
save("table1d_comments_by_ns_sample", com_stats)

# ---------------- 2. detection (all ratings of a comment, at least 4)
tool = make_tool(make_spec("gender", df))
kept = at_least_four_ratings(df)
polar = kept.groupby("item_id")["rating"].apply(tool.is_polarised)
det = pd.DataFrame([("comments with at least 4 ratings", len(polar)), ("triggers (nDFU > 0)", int(polar.sum())),
                    ("share of triggers %", round(100 * polar.mean(), 2))], columns=["statistic", "value"])
save("table2_detection", det)
polar.rename("trigger").reset_index().to_csv(OUT / "triggers_by_comment.csv", index=False)
print(f"[{time.time()-t0:.0f}s detection done]")

# ---------------- 3 + 4. attribution per characteristic (pipeline AU, one dimension at a time)
att, lab, rem, grp = [], [], [], []
RESULTS = {}
for c in MAPPINGS:
    spec = make_spec(c, df)
    res = run_dataset(spec, raw=df)
    RESULTS[spec.name] = res
    pr = res.pruned[c]
    r0 = res.tool.analyse(res.clean, "item_id", "rating", c)
    testable0 = int((r0.polarised & (r0.kept_groups.map(len) >= 2)).sum())
    au0 = int(r0.au.sum())
    final = pr.result
    testable1 = int((final.polarised & (final.kept_groups.map(len) >= 2)).sum()); au1 = int(final.au.sum())
    att.append(dict(characteristic=c, comments_in_analysis=res.clean.item_id.nunique(), ratings_in_analysis=len(res.clean),
                    triggers=int(r0.polarised.sum()), testable_triggers=testable0, polarizers=au0,
                    share_pct=round(100 * au0 / testable0, 2) if testable0 else np.nan,
                    groups_removed=", ".join(map(str, pr.removed)) or "-", testable_after_removal=testable1, polarizers_after_removal=au1,
                    share_after_removal_pct=round(100 * au1 / testable1, 2) if testable1 else np.nan))
    start = pr.history.iloc[0]["AU texts per group"]
    for g, n in sorted(start.items(), key=lambda kv: str(kv[0])):
        grp.append(dict(characteristic=c, group=g, polarizers_before_removal=n, polarizers_after_removal=pr.counts.get(g), removed=g in pr.removed,
                        meets_min_10=n >= 10))
    for _, h in pr.history.iterrows():
        rem.append(dict(characteristic=c, round=h["round"], group_removed_before_round=h["group removed before this round"], polarizers=h["AU texts"],
                        per_group=str(h["AU texts per group"])))
    au = final[final.au]
    diff = au.group_label.map(lambda d: len(set(d.values())) > 1)
    tie = au.tie_broken.map(len) > 0
    lab.append(dict(characteristic=c, polarizers=len(au), groups_hold_different_labels=int(diff.sum()),
                    share_different_pct=round(100 * diff.mean(), 2) if len(au) else np.nan, polarizers_with_a_mean_decided_label=int(tie.sum())))
    pg = res.per_group.reset_index().drop(columns="dimension"); pg.insert(0, "characteristic", c)
    grp_lab = pg
    pd.DataFrame({"item_id": au.item_id, **{f"label_{g}": au.group_label.map(lambda d, g=g: d.get(g)) for g in sorted(pr.counts, key=str)}}).to_csv(
        OUT / f"table4_labels_per_polarizer_{c}.csv", index=False)
    if c == "gender": per_group_labels = [pg]
    else: per_group_labels.append(pg)
    print(f"[{time.time()-t0:.0f}s {c} done]")
save("table3a_attribution", pd.DataFrame(att))
save("table3b_polarizers_per_group", pd.DataFrame(grp))
save("table3c_removal_rounds", pd.DataFrame(rem))
save("table4a_label_difference", pd.DataFrame(lab))
save("table4b_labels_per_group", pd.concat(per_group_labels, ignore_index=True))
print(f"total {time.time()-t0:.0f}s")

# ---------------- 5. permutation test (Appendix D.4 code), only if it finishes within 10 minutes
import threading
from polaudit.shuffling_robustness import compute_null
box = {}
def work():
    s = time.time()
    try:
        box["tables"] = compute_null(RESULTS, reps=1000, seed=42, demographic=DEMOGRAPHIC, exclude_observed=False)
    except Exception as e:
        box["error"] = repr(e)
    box["seconds"] = time.time() - s
th = threading.Thread(target=work, daemon=True); th.start(); th.join(600)
if th.is_alive():
    print("\n== permutation test: SKIPPED, the existing code did not finish within 10 minutes")
    pd.DataFrame([("permutation test", "skipped: did not finish within 10 minutes")], columns=["item", "status"]).to_csv(OUT / "table5_permutation_status.csv", index=False)
elif "error" in box:
    print("\n== permutation test: SKIPPED, the code raised", box["error"])
    pd.DataFrame([("permutation test", "skipped: " + box["error"])], columns=["item", "status"]).to_csv(OUT / "table5_permutation_status.csv", index=False)
else:
    t = box["tables"]
    print(f"\n== permutation test finished in {box['seconds']:.0f}s (observed assignment included, bootstrap reps for the gap 1000)")
    pc = t["per_characteristic"].drop(columns=["type", "null"]); pc["dataset"] = pc["dataset"].str.replace("detox_", "")
    save("table5_permutation_per_characteristic", pc)
    t["checks"].to_csv(OUT / "table5_permutation_checks.csv", index=False)
    t["per_pair"].drop(columns=[]).to_csv(OUT / "table5_permutation_per_trigger.csv", index=False)
print(f"total {time.time()-t0:.0f}s")
