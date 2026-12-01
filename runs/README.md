# Run Events

This directory contains small append-style JSONL files created per scheduled run.

Path convention:

```text
runs/YYYY-MM-DD/<run-name>-<slug>.jsonl
```

A run event file records what the scheduled task selected, skipped, or updated. Creating a new run event file avoids rewriting a growing global JSONL file.

The sole active writer is `LLM Night Lite` (new files use `llm-night-<slug>.jsonl`). Historical report names remain valid. Record actual researched windows and completion status in notes; use a null-topic marker if no candidate decisions exist. A run file alone does not certify coverage; advancement is tracked in `state/llm-news-coverage.json`.
