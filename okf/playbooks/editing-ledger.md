---
type: Playbook
title: Editing the LLM News Ledger
description: Minimal rules for agents that edit the shared ledger repository.
resource: https://github.com/4i7/LLM-News-Memo
tags: [agent-editing, jsonl, okf, ledger-maintenance]
timestamp: 2026-12-01
---

# Read Order

1. Read [`AGENTS.md`](../../AGENTS.md).
2. Read [`okf/index.md`](../index.md).
3. Read [`state/llm-news-ledger-template.md`](../../state/llm-news-ledger-template.md).
4. Read the manifest, scheduled-run playbook and [`state/llm-news-coverage.json`](../../state/llm-news-coverage.json). Never full-fetch or rewrite the legacy seed.

# Edit Rules

- Preserve JSONL validity: one complete JSON object per non-empty line.
- Preserve all existing records unless the user explicitly requests cleanup.
- Do not change field names or localize JSON keys.
- Do not convert JSONL into Markdown or fenced code blocks.
- Add one `topic` record per canonical story.
- Merge duplicate evidence into `aliases`, `known_facts`, `reinclude_only_if`, `sources`, or `notes`.
- Keep `archive/` as import evidence only.
- Keep records short enough for scheduled tasks to read every run.

# When Adding A Topic

Use the existing schema from `state/llm-news-ledger-template.md`.

Minimum checks:

- `topic_key` is stable and unique.
- `canonical_title` is short.
- `aliases` include likely duplicate names.
- `known_facts` only includes already covered facts.
- `reinclude_only_if` lists concrete future hard-delta conditions.
- `notes` records import source or uncertainty.
- `confidence` reflects source quality, not enthusiasm.

# When Updating A Known Topic

Update only the fields needed for the new hard delta:

- `last_seen_jst`
- `last_report`
- `coverage_status`
- `known_facts`
- `reinclude_only_if`
- `sources`
- `notes`

Do not create a second topic for the same story.

# Validation

Before committing:

- Parse changed topic JSON, run JSONL and coverage JSON; check required fields and references.
- Confirm canonical topic keys are unique against relevant paths/search; the catalog checks global key uniqueness.
- Advance coverage only after research and verified event/topic writeback.
- Run `git diff --check`.
- If OKF files changed, confirm every non-reserved `.md` file under `okf/` has YAML frontmatter with `type`.

# Browser Japanese overview

Every new or materially changed browser-visible topic and run event must include a grounded Japanese one-sentence `summary_ja` (ending in `。`); reports and OKF Markdown use YAML frontmatter `summary_ja`. Keep original content, sources, names and uncertainty. Historical summaries in `state/browser-summaries-ja/*.json` are presentation-only, keyed by exact source path or `runs/...jsonl#<line>`; never use them for dedupe. Inline summaries override historical sidecars. New run events must summarize the actual decision or delta, not a later topic snapshot. If an English record lacks an exact historical event translation, the browser labels its structured decision and any current related-topic overview separately from its original notes.

When updating a topic, refresh `summary_ja` in the same record. Validate the browser catalog and its tests before publication.
