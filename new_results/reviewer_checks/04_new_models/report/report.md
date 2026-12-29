# New-model labelling: report

Tables: toxic_share_and_parsing.csv, share_toxic_wide.csv, calls_by_model_prompt_dataset.csv. Accepted settings:

```
{
  "gemini35lite": {
    "model_id": "gemini-3.5-flash-lite",
    "provider": "gemini",
    "accepted_settings": {
      "thinking": {
        "thinking_level": "minimal"
      },
      "temperature": 0.0,
      "max_output_tokens": 512
    },
    "batch_size": 10,
    "prompt": "baseline_prompt (paper, unchanged)"
  },
  "gpt54mini": {
    "model_id": "gpt-5.4-mini-2026-03-17",
    "provider": "openai_compatible",
    "accepted_settings": {
      "reasoning_effort": "none",
      "temperature": 0.0,
      "max_completion_tokens": 256
    },
    "batch_size": 10,
    "prompt": "baseline_prompt (paper, unchanged)"
  }
}
```
