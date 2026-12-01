---
type: Knowledge Bundle
title: LLM News Memo OKF Bundle
description: Agent-readable editing contract for the LLM News shared ledger and explicitly separated curated reports.
okf_version: "0.2"
resource: https://github.com/4i7/LLM-News-Memo
tags: [llm-news, ledger, schedules, duplicate-control, reports, okf]
timestamp: 2026-12-01
---

# Purpose

This Open Knowledge Format bundle documents how agents should read and edit `4i7/LLM-News-Memo`.

`LLM Night Lite` is the sole active scheduled operator (daily 23:30 JST), responsible for full-day collection, source verification, dedupe, writeback, monitoring and recovery. Historical daytime reports are not a prerequisite. Coverage progress is separate from topic identity.

The current canonical duplicate-control state is sharded:

- `topics/**/*.json` contains one small topic record per canonical story.
- `runs/**/*.jsonl` contains small per-run event logs.
- `state/llm-news-seen.jsonl` is a legacy bootstrap/import seed. It must not be full-fetched or rewritten during scheduled runs.

OKF is the companion knowledge layer: it explains the contract, editing rules, scheduled-task behavior, and boundaries for explicitly requested curated reports.

# Start Here

Read these before editing or running scheduled writeback:

- [Shared Ledger Concept](concepts/llm-news-shared-ledger.md)
- [Scheduled Run Writeback Playbook](playbooks/scheduled-run-writeback.md)
- [Ledger Editing Playbook](playbooks/editing-ledger.md)
- [`state/llm-news-ledger-template.md`](../state/llm-news-ledger-template.md)
- [`state/llm-news-ledger-manifest.json`](../state/llm-news-ledger-manifest.json)
- [`state/llm-news-coverage.json`](../state/llm-news-coverage.json)

For curated GitHub utility reports, also read:

- [GitHub Repo Radar Reports](concepts/github-repo-radar-reports.md)
- [GitHub Repo Radar Scheduled Run](playbooks/github-repo-radar-scheduled-run.md)
- [GitHub Repo Radar Retrospective — 2026-07-07 to 2026-07-20](../reports/github-repo-radar/2026-07-retrospective.md)
- [GitHub Repo Radar Retrospective — 2026-07-21 to 2026-07-30](../reports/github-repo-radar/2026-07-late-retrospective.md)
- [GitHub Repo Radar Retrospective — 2026-07-31 to 2026-08-11](../reports/github-repo-radar/2026-08-early-retrospective.md)
- [GitHub Repo Radar Retrospective — 2026-08-12 to 2026-08-18](../reports/github-repo-radar/2026-08-mid-retrospective.md)
- [GitHub Repo Radar Retrospective — 2026-08-19 to 2026-08-25](../reports/github-repo-radar/2026-08-late-retrospective.md)
- [GitHub Repo Radar Retrospective — 2026-08-26 to 2026-08-31](../reports/github-repo-radar/2026-08-end-retrospective.md)
- [GitHub Repo Radar Retrospective — 2026-09-01 to 2026-09-10](../reports/github-repo-radar/2026-09-early-retrospective.md)
- [GitHub Repo Radar Retrospective — 2026-09-11 to 2026-09-17](../reports/github-repo-radar/2026-09-mid-retrospective.md)
- [GitHub Repo Radar Retrospective — 2026-09-18 to 2026-09-29](../reports/github-repo-radar/2026-09-late-retrospective.md)

# Rules

- `topics/**/*.json` and `runs/**/*.jsonl` are current duplicate-control state.
- `state/llm-news-ledger-template.md` is the schema and update contract.
- `state/llm-news-ledger.md` is the human-readable LLM News summary.
- `state/llm-news-seen.jsonl` is legacy import/bootstrap data only. Do not rewrite it from scheduled tasks.
- `archive/` contains import evidence only, not current state.
- `reports/` contains explicitly requested curated material and is not canonical LLM News state.
- `okf/` explains how agents should preserve and update both the ledger contract and report boundaries.

# Browser presentation

Every new or materially changed browser-visible topic and run event must include a grounded Japanese one-sentence `summary_ja` (ending in `。`); reports and OKF Markdown use YAML frontmatter `summary_ja`. Keep original content, sources, names and uncertainty. Historical summaries in `state/browser-summaries-ja/*.json` are presentation-only, keyed by exact source path or `runs/...jsonl#<line>`; never use them for dedupe. Inline summaries override historical sidecars. New run events must summarize the actual decision or delta, not a later topic snapshot. If an English record lacks an exact historical event translation, the browser labels its structured decision and any current related-topic overview separately from its original notes.

The catalog build rejects missing or malformed topic/report/guide summaries and indexes Japanese overview text for search. Preserve historical source records.

# Failure principle

If a scheduled task cannot safely update the ledger, it must report the failure explicitly. It must not pretend dedupe or writeback succeeded.

Scheduled LLM News tasks must not use `reports/` as duplicate-control input or modify reports as part of routine writeback.
