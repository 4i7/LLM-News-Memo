# Agent Editing Rules

This repo is the durable LLM/AI intelligence ledger. `LLM Night Lite` is the sole active scheduled operator; historical report labels impose no dependency.

Before editing, read:

1. `okf/index.md`
2. `okf/playbooks/editing-ledger.md`
3. `okf/playbooks/scheduled-run-writeback.md`
4. `state/llm-news-ledger-template.md`
5. `state/llm-news-ledger-manifest.json`
6. `state/llm-news-ledger.md`
7. `state/llm-news-coverage.json`

## Current storage model

Canonical duplicate-control state is sharded:

- `topics/**/*.json` contains one small JSON topic record per canonical story.
- `runs/**/*.jsonl` contains small per-run event logs.
- `state/llm-news-coverage.json` tracks verified research windows and historical recovery; advance only after verified writeback.
- `state/llm-news-seen.jsonl` is a legacy bootstrap/import file. Scheduled tasks must not full-fetch or rewrite it.

The OKF files explain how to edit and consume the ledger; they do not replace the JSON schemas.

Do not rewrite history, rename JSON keys, localize JSON keys, convert JSON/JSONL into Markdown, or delete existing records unless the user explicitly requests cleanup.

If you change edit rules, schedule behavior, or the meaning of fields, update the OKF playbook and `okf/log.md` in the same commit.

## Browser summary contract

Every new or materially changed browser-visible topic and run event must include a grounded Japanese one-sentence `summary_ja` (ending in `。`); reports and OKF Markdown use YAML frontmatter `summary_ja`. Keep original content, sources, names and uncertainty. Historical summaries in `state/browser-summaries-ja/*.json` are presentation-only, keyed by exact source path or `runs/...jsonl#<line>`; never use them for dedupe. Inline summaries override historical sidecars. New run events must summarize the actual decision or delta, not a later topic snapshot. If an English record lacks an exact historical event translation, the browser labels its structured decision and any current related-topic overview separately from its original notes.
Validate the complete catalog before publishing. Do not rewrite historical event logs merely to translate them.
