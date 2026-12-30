"""Shared loading for the Wikipedia Detox feasibility check. Reads the three TSV files only; no model or API call."""
import sys
sys.dont_write_bytecode = True
from pathlib import Path
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "polaudit" / "src"))
from polaudit.spec import DatasetSpec            # noqa: E402

DATA = ROOT / "datasets" / "wiki_detox"
OUT = Path(__file__).resolve().parent
CACHE = Path(r"C:\Users\Sokratis\AppData\Local\Temp\claude\s\253666637911\scratchpad\detox_cache")

# group definitions; a value that is not listed is excluded for that characteristic only
MAPPINGS = {
    "gender": ("gender", {"male": "male", "female": "female"}),
    "age": ("age_group", {"18-30": "18-30", "30-45": "30-45", "45-60": "45+", "Over 60": "45+"}),
    "education": ("education", {"hs": "high school", "bachelors": "college degree",
                                "masters": "graduate degree", "doctorate": "graduate degree", "professional": "graduate degree"}),
    "english_first_language": ("english_first_language", {1: "yes", 0: "no"}),
}
DEMOGRAPHIC = ("gender", "age")          # (D) in the pipeline's sense; education and English are (N)


def load_long() -> pd.DataFrame:
    ann = pd.read_csv(DATA / "toxicity_annotations.tsv", sep="\t")
    com = pd.read_csv(DATA / "toxicity_annotated_comments.tsv", sep="\t", usecols=["rev_id", "comment", "ns", "sample", "split"])
    dem = pd.read_csv(DATA / "toxicity_worker_demographics.tsv", sep="\t")
    df = ann.merge(com, on="rev_id", how="left", validate="m:1").merge(dem, on="worker_id", how="left", validate="m:1")
    df["rating"] = (3 - df["toxicity_score"]).astype(int)            # 1 = very healthy ... 5 = very toxic
    df["item_id"] = df["rev_id"]
    df["text"] = df["comment"]
    df["has_demographics"] = df["worker_id"].isin(dem["worker_id"])
    return df


def at_least_four_ratings(table: pd.DataFrame) -> pd.DataFrame:
    return table[table.groupby("item_id")["rating"].transform("size") >= 4]


def make_spec(characteristic: str, df: pd.DataFrame) -> DatasetSpec:
    return DatasetSpec(name=f"detox_{characteristic}", load=lambda root: df, dimensions={characteristic: MAPPINGS[characteristic]},
                       scale_max=5, toxic_threshold=4,            # rating >= 4 is toxicity_score < 0; neutral (rating 3) is civil
                       prefilter=at_least_four_ratings, item_word="comment", annotator_column="worker_id", rating_column="rating")
