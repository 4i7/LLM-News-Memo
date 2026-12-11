"""Regression tests for the read-only Pages catalog."""
import json
import tempfile
import unittest
from pathlib import Path

from tools.build_site_catalog import build_catalog, render_markdown


class CatalogTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        for folder in ("topics/acme", "runs/2026-11-23", "reports/llm-news", "okf", "state"):
            (self.root / folder).mkdir(parents=True, exist_ok=True)
        (self.root / "topics/acme/story.json").write_text(json.dumps({
            "record_type":"topic", "schema_version":2, "topic_key":"acme/story/2026-11-23",
            "canonical_title":"A new model", "first_seen_jst":"2026-11-23T12:00:00+09:00",
            "last_seen_jst":"2026-11-23T23:00:00+09:00", "organizations":["Acme"],
            "known_facts":["Verified launch"], "coverage_status":"covered", "sources":["https://example.org"]
        }), encoding="utf-8")
        (self.root / "runs/2026-11-23/night.jsonl").write_text(
            json.dumps({"record_type":"run_event","schema_version":2,"run_name":"LLM Night Lite",
            "run_time_jst":"2026-11-23T23:30:00+09:00","classification":"FOLLOW_UP",
            "topic_key":"acme/story/2026-11-23","notes":"New evidence"})+"\n",encoding="utf-8")
        (self.root / "reports/llm-news/sample.md").write_text(
            "---\ntitle: Test Report\ndescription: Important notes\ncreated: 2026-11-23\n"
            "tags: [research, model]\n---\n\n# Heading\n\nSafe **Markdown** and [guide](../../okf/guide.md).\n",
            encoding="utf-8")
        (self.root / "okf/guide.md").write_text("# Guide\n\nInstructions.",encoding="utf-8")
        (self.root / "state/llm-news-ledger.md").write_text("# Ledger\n",encoding="utf-8")

    def tearDown(self):
        self.temp.cleanup()

    def test_counts_references_and_content(self):
        index = build_catalog(self.root)
        self.assertEqual(index["counts"],{"topics":1,"runs":1,"reports":1,"references":2,"total":5})
        self.assertIsNone(index["coverage"])
        self.assertEqual(index["years"],["2026"])
        topic = next(doc for doc in index["documents"] if doc["kind"] == "topic")
        run = next(doc for doc in index["documents"] if doc["kind"] == "run")
        report = next(doc for doc in index["documents"] if doc["kind"] == "report")
        self.assertEqual(run["relatedTopicId"],topic["id"])
        self.assertEqual(run["status"],"FOLLOW_UP")
        self.assertEqual(topic["sortDate"],"2026-11-23T23:00:00+09:00")
        self.assertIn("<strong>Markdown</strong>",report["bodyHtml"])
        self.assertIn("github.com/4i7/LLM-News-Memo/blob/main/okf/guide.md",report["bodyHtml"])

    def test_article_dates_are_valid_and_use_jst(self):
        cases = [
            ("releases/official.md", "updated: 2026-01-01\ncreated: 2025-12-30\n", "2026-01-01"),
            ("releases/jst.md", "timestamp: 2026-01-01T23:30:00+09:00\n", "2026-01-01T23:30:00+09:00"),
            ("releases/fraction.md", "timestamp: 2026-01-01T23:30:00.7+09:00\n", "2026-01-01T23:30:00.700000+09:00"),
            ("releases/utc.md", "created: 2025-12-31T15:10:00Z\n", "2026-01-01T00:10:00+09:00"),
            ("releases/east.md", "date: 2026-01-01T01:30:00+12:00\n", "2025-12-31T22:30:00+09:00"),
            ("releases/invalid-date.md", "updated: 2026-02-29\ncreated: 2024-02-29\n", "2024-02-29"),
            ("releases/2026-03-01-local.md", "timestamp: 2026-07-30T12:13:00\n", "2026-03-01"),
            ("releases/2026-03-02-prose.md", "timestamp: around 2026-08-01\n", "2026-03-02"),
            ("releases/2026-02-31-invalid.md", "timestamp: 2026-02-28T10:00:00+01:60\n", ""),
            ("releases/invalid-clock.md", "created: 2026-02-28T24:00:00Z\n", ""),
            ("releases/invalid-layout.md", "created: 02/28/2026\n", ""),
        ]
        for name, meta, _ in cases:
            path = self.root / "reports" / name
            path.parent.mkdir(exist_ok=True)
            path.write_text("---\n" + meta + "---\n# Report\n", encoding="utf-8")
        docs = {doc["path"]: doc for doc in build_catalog(self.root)["documents"]}
        for name, _, expected in cases:
            with self.subTest(name=name):
                doc = docs["reports/" + name]
                self.assertEqual((doc["date"], doc["sortDate"], doc["year"]),
                                 (expected[:10], expected, expected[:4]))

    def test_new_files_automatically_appear(self):
        before = build_catalog(self.root)["counts"]["topics"]
        original = json.loads((self.root / "topics/acme/story.json").read_text())
        original["topic_key"] = "acme/another/2026-11-24"
        (self.root / "topics/acme/new.json").write_text(json.dumps(original))
        self.assertEqual(build_catalog(self.root)["counts"]["topics"],before+1)

    def test_legacy_files_are_not_read_or_modified(self):
        legacy = self.root / "state/llm-news-seen.jsonl"
        legacy.write_text("INVALID OLD JSONL (not canonical)",encoding="utf-8")
        before = legacy.read_bytes()
        self.assertEqual(build_catalog(self.root)["counts"]["topics"],1)
        self.assertEqual(legacy.read_bytes(),before)

    def test_single_owner_cursor_and_historical_labels(self):
        manifest = self.root / "state/llm-news-ledger-manifest.json"
        manifest.write_text(json.dumps({"operation_mode":"single_owner_full_day"}))
        cursor = self.root / "state/llm-news-coverage.json"
        with self.assertRaisesRegex(ValueError, "Missing coverage cursor"):
            build_catalog(self.root)
        state = {"schema_version":1,"active_run_name":"LLM Night Lite",
                 "live":{"bootstrap_from_jst":"2026-11-23T00:00:00+09:00",
                         "covered_through_jst":None,"last_verified_run_event":None},
                 "historical_backfill":{"from_jst":"2026-09-11T12:00:00+09:00",
                         "remaining_until_jst":"2026-11-23T00:00:00+09:00","last_verified_run_event":None},
                 "last_verified_at_jst":None}
        state["historical_backfill"]["from_jst"]="20260911T120000+09:00"
        cursor.write_text(json.dumps(state))
        self.assertEqual(build_catalog(self.root)["coverage"], {
            "liveStart": state["live"]["bootstrap_from_jst"], "liveEnd": None,
            "historyStart": "2026-09-11T12:00:00+09:00",
            "historyEnd": state["historical_backfill"]["remaining_until_jst"],
        })
        old = self.root / "runs/2026-11-23/midday.jsonl"
        old.write_text(json.dumps({"record_type":"run_event","run_name":"LLM Midday Brief",
                                  "classification":"DUPLICATE","topic_key":"acme/story/2026-11-23"})+"\n")
        event = self.root / "runs/2026-11-23/llm-night-no-news.jsonl"
        event.write_text(json.dumps({"record_type":"run_event","schema_version":2,
            "run_name":"LLM Night Lite","run_time_jst":"2026-11-23T23:30:00+09:00",
            "classification":"ONGOING_NO_NEWS","topic_key":None,"topic_record_path":None,
            "notes":"Completed research window; no candidate decisions"})+"\n")
        state["live"].update(covered_through_jst="2026-11-23T23:30:00+09:00",
                             last_verified_run_event="runs/2026-11-23/llm-night-no-news.jsonl")
        state["last_verified_at_jst"]="2026-11-23T23:31:00+09:00"
        cursor.write_text(json.dumps(state))
        index = build_catalog(self.root)
        self.assertEqual(index["coverage"]["liveEnd"],state["live"]["covered_through_jst"])
        self.assertEqual(index["counts"]["runs"],3)
        self.assertTrue(any(d.get("tags") == ["LLM Midday Brief"] for d in index["documents"]))
        event.unlink()
        with self.assertRaisesRegex(ValueError, "Missing coverage event"):
            build_catalog(self.root)

    def test_japanese_summary_coverage_and_search(self):
        manifest = self.root / "state/llm-news-ledger-manifest.json"
        manifest.write_text(json.dumps({"browser_summary_policy":"ja_one_sentence_v1"}))
        sidecars = self.root / "state/browser-summaries-ja"
        sidecars.mkdir()
        (self.root / "state/browser-summary-legacy-runs.json").write_text(json.dumps(["runs/2026-11-23/night.jsonl"]))
        with self.assertRaisesRegex(ValueError, "Missing or invalid Japanese summary"):
            build_catalog(self.root)
        data = {
            "topics/acme/story.json":"新しいモデルを公開しました。",
            "reports/llm-news/sample.md":"調査結果をまとめています。",
            "okf/guide.md":"運用手順を説明しています。",
            "state/llm-news-ledger.md":"台帳の管理規則です。"
        }
        (sidecars / "history.json").write_text(json.dumps(data,ensure_ascii=False),encoding="utf-8")
        index = build_catalog(self.root)
        self.assertTrue(all(doc.get("summaryJa") for doc in index["documents"]))
        topic = next(doc for doc in index["documents"] if doc["kind"] == "topic")
        run = next(doc for doc in index["documents"] if doc["kind"] == "run")
        self.assertIn("新しいモデル",topic["searchText"])
        self.assertEqual(run["summaryJa"],topic["summaryJa"])
        self.assertIn("当時の差分ではありません",run["summaryContext"])
        self.assertEqual(run["summary"],"New evidence")
        topic_file = self.root / "topics/acme/story.json"
        value = json.loads(topic_file.read_text())
        value["summary_ja"] = "追加検証の結果を確認しました。"
        topic_file.write_text(json.dumps(value))
        topic = next(doc for doc in build_catalog(self.root)["documents"] if doc["kind"] == "topic")
        self.assertEqual(topic["summaryJa"],value["summary_ja"])
        self.assertIn(value["summary_ja"],topic["searchText"])
        new_run = self.root / "runs/2026-11-23/new.jsonl"
        new_run.write_text((self.root / "runs/2026-11-23/night.jsonl").read_text())
        with self.assertRaisesRegex(ValueError, "Missing Japanese summary for new run event"):
            build_catalog(self.root)

    def test_event_translation_overrides_historical_fallback(self):
        path = self.root / "runs/2026-11-23/night.jsonl"
        value = json.loads(path.read_text())
        value["summary_ja"] = "新たな根拠を確認しました。"
        path.write_text(json.dumps(value)+"\n")
        run = next(doc for doc in build_catalog(self.root)["documents"] if doc["kind"] == "run")
        self.assertEqual(run["summaryJa"],value["summary_ja"])
        self.assertNotIn("summaryContext",run)

    def test_invalid_jsonl_fails_build(self):
        (self.root / "runs/2026-11-23/night.jsonl").write_text("{bad json\n")
        with self.assertRaisesRegex(ValueError,"night.jsonl:1"):
            build_catalog(self.root)

    def test_html_is_escaped_and_unsafe_links_rejected(self):
        output = render_markdown("<script>alert(1)</script>\n\n[x](javascript:alert(1))",
                                 "reports/test.md")
        self.assertNotIn("<script>",output)
        self.assertNotIn('href="javascript:',output)
        self.assertIn("&lt;script&gt;",output)


if __name__ == "__main__":
    unittest.main()
