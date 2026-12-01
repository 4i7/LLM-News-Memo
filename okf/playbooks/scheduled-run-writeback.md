---
type: Playbook
title: Scheduled Run Writeback
description: Single-owner full-day research, recovery and verified writeback protocol.
resource: https://github.com/4i7/LLM-News-Memo
tags: [schedule, writeback, github-connector, duplicate-control, coverage]
timestamp: 2026-12-01
---

# Scope

LLM Night Lite (daily 23:30 JST) is the only active scheduled operator. Own collection, source verification, dedupe, selection, follow-up, persistence, backlog recovery and maintenance end to end. No daytime report or prior chat is required; historical labels and records remain valid.

# Start and coverage

Read from main via the connected GitHub app: okf/index.md, okf/concepts/llm-news-shared-ledger.md, this playbook, state/llm-news-ledger-manifest.json, state/llm-news-ledger-template.md, state/llm-news-ledger.md and state/llm-news-coverage.json. Parse the manifest and cursor; inspect recent run directories and the referenced verified events. Record actual JST research cutoff, never a future time.

- Live window: [live.covered_through_jst (or live.bootstrap_from_jst if null), actual cutoff). Normally about 24 hours, without a noon boundary. Search a bounded 48-hour late-indexing overlap before the start where relevant and dedupe all results. If behind, split into manageable chronological slices; advance only the completed contiguous prefix.
- Historical backfill: [historical_backfill.from_jst, historical_backfill.remaining_until_jst). Process bounded newest-first slices (normally one JST day per run, after live coverage); shrink the outstanding interval only for a completed contiguous slice. Preserve pending work if constrained. Historical discoveries retain their original event/publication dates, not today's date.
- Completion means the stated reasonable search plan was executed and selected evidence persisted, not exhaustive global discovery. Old night-only runs and manually reconstructed events do not prove full-day coverage. Never advance over an unsearched interval.
- Search primary releases/docs/model cards, GitHub/Hugging Face/arXiv, credible reporting and targeted technical community evidence. Cover frontier/open/local models, inference/benchmarks, coding/agent tooling, costs/API availability, security/safety and material compute/industry/regulatory developments. Prioritize consequential technical and operational changes. Record publication and event times separately where available, source URLs and uncertainty.

# Selection and reconciliation

1. Build candidates with stable topic_key, canonical_title, aliases, organizations, products and sources. Search keys, titles, aliases and URLs; inspect exact paths or relevant directories when search is inconclusive. Fetch only matching small topic JSONs. Legacy seed is bounded lookup only; never full-fetch or rewrite it. Archive and curated reports are not active dedupe.
2. Classify NEW, FOLLOW_UP, DUPLICATE, ONGOING_NO_NEWS or UNCONFIRMED_SIGNAL. Every FOLLOW_UP requires a concrete sentence beginning 前回からの差分:. Without a hard delta, exclude as duplicate/ongoing. Retain high-value uncertain signals as watch_only where appropriate; do not promote uncertain facts.
3. Inspect missing or partial runs and recent topic writes without corresponding events; reconcile using actual history, commit evidence and source verification. Recover missing events with explicit provenance, not fabricated historical success. Already-written topics from interrupted runs must not silently suppress their missing event records.
4. Include only verified NEW, strong FOLLOW_UP and labeled high-signal UNCONFIRMED_SIGNAL in the main report. When constrained, reduce optional prose and breadth, persist strongest verified work and leave incomplete intervals pending. No arbitrary cap on material findings and no padding.

# Writeback and completion gate

Before final output:

1. Create one small topics/<topic_key>.json for each new covered topic; merge only matching records for follow-ups. Preserve schema 2, stable keys, prior evidence and sources. Use actual first/last-seen timestamps; new last_report is LLM Night Lite.
2. Create a small runs/YYYY-MM-DD/llm-night-<slug>.jsonl for each execution (unique suffix on recovery/retry; never overwrite history). Include selected and important skipped/watch decisions, actual run timestamp and researched windows/status in notes. If no decisions exist, write a run-level ONGOING_NO_NEWS marker with null topic_key and null topic_record_path, stating no news or incomplete research explicitly. This marker is not a topic or proof of coverage.
3. Verify returned commit SHAs and re-fetch changed topic and event files at committed revisions/main. Validate JSON/JSONL and linked paths. Do not mark report-only runs OK.
4. Only after successful writeback and verification, update the coverage cursor using the current blob SHA. Advance live and historical independently for completed contiguous intervals only; leave failed/unsearched windows unchanged. Record the event path for each advancement and actual verification timestamp. Preserve migration bounds. Re-read/merge/retry once on SHA conflict, never force overwrite. Re-fetch cursor at its returned commit and main; verify event and topic references at final HEAD. If no interval completes, leave cursor unchanged. Sequential writes must update cursor last.
5. Optionally update human summary only for material policy/treatment changes. No unrelated repo fallback, archive writes or legacy JSONL rewrites; curated reports stay separate.

# Japanese browser presentation

Every new or materially changed browser-visible topic and run event must include a grounded Japanese one-sentence `summary_ja` (ending in `。`); reports and OKF Markdown use YAML frontmatter `summary_ja`. Keep original content, sources, names and uncertainty. Historical summaries in `state/browser-summaries-ja/*.json` are presentation-only, keyed by exact source path or `runs/...jsonl#<line>`; never use them for dedupe. Inline summaries override historical sidecars. New run events must summarize the actual decision or delta, not a later topic snapshot. If an English record lacks an exact historical event translation, the browser labels its structured decision and any current related-topic overview separately from its original notes.

Write and verify `summary_ja` together with each new or changed topic/run record before advancing coverage. For new reports or guides, follow the same rule. Do not fetch or rewrite all historical presentation sidecars during each run.

# Failure behavior

Actual required GitHub read failure: LEDGER_READ_FAILED; parse failure: LEDGER_PARSE_FAILED; actual write failure: LEDGER_WRITE_FAILED; verification failure: LEDGER_VERIFY_FAILED. Unattempted required work: EXECUTION_INCOMPLETE. Research incomplete but verified persistence: COVERAGE_PARTIAL. Disclose exact failures and outstanding intervals. Continue independent safe work if possible. Never use 4i7/knowledge-distiller or other repositories for fallback.

A successful scheduler delivery is not proof of completion. Report actual commit SHAs, verified coverage, outstanding historical interval and next-run watch priorities in concise Japanese. Complete persistence and verification before composing the report.
