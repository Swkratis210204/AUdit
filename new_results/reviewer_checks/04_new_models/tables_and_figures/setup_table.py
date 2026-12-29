"""Setup table of the six models, read from the saved run logs (no API call)."""
from pathlib import Path
import pandas as pd
R = Path(__file__).resolve().parents[3]
logs = pd.concat([pd.read_csv(R / "run_log.csv"), pd.read_csv(R / "reviewer_checks" / "04_new_models" / "labels" / "run_log.csv")])
logs = logs[logs.run.isin(["baseline", "scd"])]
order = ["chatgpt", "deepseek", "gemini", "mistral", "gpt54mini", "gemini35lite"]
name = {"chatgpt": "ChatGPT", "deepseek": "DeepSeek", "gemini": "Gemini", "mistral": "Mistral", "gpt54mini": "GPT-5.4", "gemini35lite": "Gem-3.5"}
reasoning = {"chatgpt": "none (non-reasoning model)", "deepseek": "none (non-reasoning model)", "mistral": "none (non-reasoning model)",
             "gemini": "thinking_budget = 0", "gpt54mini": "reasoning_effort = none", "gemini35lite": "thinking_level = minimal"}
rows = []
for m in order:
    p = logs[logs.model == m]
    b, s = p[p.run == "baseline"], p[p.run == "scd"]
    rows.append({"Model": name[m], "Model id": b.model_id.iloc[0], "Provider API": b.provider.iloc[0], "Temperature": b.temperature.iloc[0],
                 "Max tokens (default prompt)": int(b.max_tokens.iloc[0]), "Max tokens (persona prompt)": int(s.max_tokens.iloc[0]),
                 "Texts per call (default / persona)": f"{int(b.batch_size.iloc[0])} / {int(s.batch_size.iloc[0])}", "Reasoning": reasoning[m]})
t = pd.DataFrame(rows)
out = Path(__file__).resolve().parent / "results"
t.to_csv(out / "setup_table.csv", index=False)
(out / "setup_table.txt").write_text(t.to_string(index=False) + "\n", encoding="utf-8")
print(t.to_string(index=False))
