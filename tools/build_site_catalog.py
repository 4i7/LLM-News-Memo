#!/usr/bin/env python3
"""Build a read-only Pages index; never modify canonical/legacy ledger data."""
from __future__ import annotations

import argparse
import html
import json
import re
from datetime import datetime, timedelta, timezone
from pathlib import Path
from urllib.parse import quote, urljoin, urlsplit

import mistune

ROOT = Path(__file__).resolve().parents[1]
REPO = "https://github.com/4i7/LLM-News-Memo"
DATE = re.compile(r"\b20\d{2}-\d{2}-\d{2}\b")
ARTICLE_STAMP = re.compile(
    r"20[0-9]{2}-[0-9]{2}-[0-9]{2}"
    r"(?:T[0-9]{2}:[0-9]{2}(?::[0-9]{2}(?:\.[0-9]{1,6})?)?"
    r"(?:Z|[+-](?:[01][0-9]|2[0-3]):[0-5][0-9]))?"
)
JST = timezone(timedelta(hours=9))
FRONTMATTER = re.compile(r"\A---\s*\n(.*?)\n---\s*\n", re.DOTALL)


def relative(path: Path, root: Path) -> str:
    return path.relative_to(root).as_posix()


def link_to(path: str) -> str:
    return REPO + "/blob/main/" + quote(path, safe="/")


def array(value: object) -> list[str]:
    return [str(item) for item in value if item is not None] if isinstance(value, list) else []


def search_text(*items: object) -> str:
    return " ".join(json.dumps(item, ensure_ascii=False) if isinstance(item, (dict, list)) else str(item) for item in items if item is not None)


def frontmatter(raw: str) -> tuple[dict, str]:
    match = FRONTMATTER.match(raw)
    if not match:
        return {}, raw
    meta = {}
    for line in match.group(1).splitlines():
        found = re.match(r"^([a-zA-Z_][\w-]*):\s*(.*)$", line)
        if not found:
            continue
        key, value = found.groups()
        value = value.strip().strip('"').strip("'")
        meta[key] = [x.strip().strip('"').strip("'") for x in value[1:-1].split(",") if x.strip()] if value.startswith("[") and value.endswith("]") else value
    return meta, raw[match.end():]


def summary(body: str) -> str:
    for line in body.splitlines():
        line = line.strip()
        if not line or line.startswith(("#", ">", "|", "-", "*", chr(96) * 3)):
            continue
        if re.match(r"^\d+\.\s", line):
            continue
        return re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", line).replace("**", "")[:300]
    return ""


class SafeRenderer(mistune.HTMLRenderer):
    def __init__(self, path: str):
        super().__init__(escape=True)
        self.path = path

    def allowed(self, url: str, image: bool = False) -> str | None:
        if not url or url.startswith("//"):
            return None
        scheme = urlsplit(url).scheme.lower()
        if scheme and scheme not in ("http", "https", "mailto"):
            return None
        if scheme:
            return url
        base = ("https://raw.githubusercontent.com/4i7/LLM-News-Memo/main/" if image else REPO + "/blob/main/") + quote(self.path, safe="/")
        return urljoin(base, url)

    def link(self, text: str, url: str, title: str | None = None) -> str:
        dest = self.allowed(url)
        if not dest:
            return text
        title_attr = ' title="' + html.escape(title, quote=True) + '"' if title else ""
        return '<a target="_blank" rel="noopener noreferrer" href="' + html.escape(dest, quote=True) + '"' + title_attr + ">" + text + "</a>"

    def image(self, text: str, url: str, title: str | None = None) -> str:
        dest = self.allowed(url, image=True)
        if not dest:
            return text
        alt = html.escape(re.sub(r"<[^>]*>", "", text), quote=True)
        return '<img loading="lazy" alt="' + alt + '" src="' + html.escape(dest, quote=True) + '">'


def render_markdown(body: str, path: str) -> str:
    return mistune.create_markdown(renderer=SafeRenderer(path), plugins=["table", "strikethrough"])(body)


def topic(path: Path, root: Path) -> dict:
    name = relative(path, root)
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict) or data.get("record_type") != "topic" or not data.get("topic_key"):
        raise ValueError("Invalid topic: " + name)
    first = str(data.get("first_seen_jst") or "")
    last = str(data.get("last_seen_jst") or first)
    key = str(data["topic_key"])
    title = str(data.get("canonical_title") or key)
    facts = array(data.get("known_facts"))
    found = DATE.search(name)
    return {
        "id": "topic:" + name, "kind": "topic", "path": name, "topicKey": key,
        "title": title, "summary": facts[0] if facts else str(data.get("notes") or data.get("treatment") or ""),
        "date": first, "sortDate": last, "year": first[:4] or (found.group(0)[:4] if found else ""),
        "status": str(data.get("coverage_status") or "unknown"),
        "organizations": array(data.get("organizations")),
        "tags": [str(data.get("event_type") or "other")] + array(data.get("products")),
        "searchText": search_text(data), "detail": data, "_summary_ja": data.get("summary_ja")
    }


def run_events(path: Path, root: Path, topics: dict[str, dict]) -> list[dict]:
    name = relative(path, root)
    result = []
    for lineno, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        if not line.strip():
            continue
        try:
            data = json.loads(line)
        except json.JSONDecodeError as exc:
            raise ValueError(f"{name}:{lineno}: {exc}") from exc
        if not isinstance(data, dict) or data.get("record_type") != "run_event":
            raise ValueError(f"Invalid run event: {name}:{lineno}")
        key = str(data.get("topic_key") or "")
        matching = topics.get(key, {})
        stamp = str(data.get("run_time_jst") or name.split("/")[1])
        result.append({
            "id": "run:" + name + "#" + str(lineno), "kind": "run", "path": name,
            "line": lineno, "topicKey": key, "relatedTopicId": matching.get("id"),
            "title": matching.get("title") or key or "Run event", "summary": str(data.get("notes") or ""),
            "date": stamp, "sortDate": stamp, "year": stamp[:4],
            "status": str(data.get("classification") or "unknown"),
            "organizations": matching.get("organizations", []),
            "tags": [str(data.get("run_name") or "")],
            "searchText": search_text(data, matching.get("title"), matching.get("organizations")),
            "detail": data
        })
    return result


def article_sort_date(value: object) -> str:
    """Keep exact dates and normalize valid, explicitly zoned timestamps to JST."""
    if not isinstance(value, str) or not ARTICLE_STAMP.fullmatch(value):
        return ""
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return ""
    return parsed.astimezone(JST).isoformat() if parsed.tzinfo else parsed.date().isoformat()


def article(path: Path, root: Path, kind: str) -> dict:
    name = relative(path, root)
    meta, body = frontmatter(path.read_text(encoding="utf-8"))
    heading = re.search(r"^#\s+(.+)$", body, re.MULTILINE)
    title = str(meta.get("title") or (heading.group(1) if heading else path.stem.replace("-", " ")))
    description = str(meta.get("description") or summary(body))
    dates = (article_sort_date(meta.get(key)) for key in ("updated", "timestamp", "created", "date"))
    stamp = next((value for value in dates if value), "")
    if not stamp:
        found = DATE.search(name)
        stamp = article_sort_date(found.group(0)) if found else ""
    tags = meta.get("tags") if isinstance(meta.get("tags"), list) else []
    return {
        "id": kind + ":" + name, "kind": kind, "path": name,
        "title": title, "summary": description, "date": stamp[:10], "sortDate": stamp,
        "year": stamp[:4], "status": str(meta.get("status") or "published"),
        "organizations": [], "tags": tags, "searchText": search_text(title, description, tags, body),
        "bodyHtml": render_markdown(body, name), "_summary_ja": meta.get("summary_ja")
    }


def validate_coverage(root: Path) -> dict | None:
    """Validate the optional migration-era cursor without treating it as dedupe data."""
    manifest = root / "state" / "llm-news-ledger-manifest.json"
    cursor = root / "state" / "llm-news-coverage.json"
    required = manifest.is_file() and json.loads(manifest.read_text(encoding="utf-8")).get("operation_mode") == "single_owner_full_day"
    if not cursor.is_file():
        if required:
            raise ValueError("Missing coverage cursor")
        return
    data = json.loads(cursor.read_text(encoding="utf-8"))
    if data.get("schema_version") != 1 or data.get("active_run_name") != "LLM Night Lite":
        raise ValueError("Invalid coverage cursor schema or owner")

    def stamp(value: str) -> datetime:
        if not isinstance(value, str) or not value.endswith("+09:00"):
            raise ValueError("Coverage timestamps must be explicit JST")
        return datetime.fromisoformat(value)

    def verify_event(value: object) -> None:
        if not isinstance(value, str) or not re.fullmatch(r"runs/20\d{2}-\d{2}-\d{2}/llm-night-[A-Za-z0-9_-]+\.jsonl", value):
            raise ValueError("Invalid coverage event path")
        path = root / value
        if not path.is_file():
            raise ValueError("Missing coverage event: " + value)
        rows = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]
        if not rows or any(row.get("record_type") != "run_event" or row.get("run_name") != data["active_run_name"] for row in rows):
            raise ValueError("Invalid coverage event: " + value)

    live = data["live"]
    historical = data["historical_backfill"]
    bootstrap = stamp(live["bootstrap_from_jst"])
    start = stamp(historical["from_jst"])
    remaining = stamp(historical["remaining_until_jst"])
    if not start <= remaining <= bootstrap:
        raise ValueError("Invalid historical coverage interval")
    end = live["covered_through_jst"]
    if end is not None:
        if stamp(end) <= bootstrap:
            raise ValueError("Invalid live coverage end")
        verify_event(live["last_verified_run_event"])
    elif live["last_verified_run_event"] is not None:
        raise ValueError("Unadvanced live cursor has event pointer")
    if remaining < bootstrap:
        verify_event(historical["last_verified_run_event"])
    elif historical["last_verified_run_event"] is not None:
        raise ValueError("Unadvanced historical cursor has event pointer")
    if end is not None or remaining < bootstrap:
        checked = stamp(data["last_verified_at_jst"])
        if end is not None and checked < stamp(end):
            raise ValueError("Coverage verification predates live end")
    elif data["last_verified_at_jst"] is not None:
        raise ValueError("Unadvanced cursor has verification timestamp")
    return {
        "liveStart": bootstrap.isoformat(), "liveEnd": stamp(end).isoformat() if end is not None else None,
        "historyStart": start.isoformat(), "historyEnd": remaining.isoformat(),
    }


JA = re.compile(r"[\u3041-\u3096\u30a1-\u30fa\u3400-\u9fff]")
RUN_LABELS = {"NEW":"新規採用", "FOLLOW_UP":"続報採用", "DUPLICATE":"重複除外",
              "ONGOING_NO_NEWS":"新事実なし・継続監視", "UNCONFIRMED_SIGNAL":"未確認情報"}


def japanese_sentence(value: object) -> bool:
    return isinstance(value, str) and bool(JA.search(value)) and "\n" not in value and value.endswith("。") and value.count("。") == 1


def load_ja_summaries(root: Path) -> dict[str, str]:
    result = {}
    for path in sorted((root / "state" / "browser-summaries-ja").glob("*.json")):
        data = json.loads(path.read_text(encoding="utf-8"))
        if not isinstance(data, dict):
            raise ValueError("Invalid Japanese summary map: " + str(path))
        for key, value in data.items():
            if key in result or not japanese_sentence(value):
                raise ValueError("Duplicate or invalid Japanese summary: " + key)
            result[key] = value
    return result


def apply_ja_summary(doc: dict, value: object, strict: bool) -> None:
    if not japanese_sentence(value):
        if value is not None or strict:
            raise ValueError("Missing or invalid Japanese summary: " + doc["id"])
        return
    doc["summaryJa"] = value
    doc["searchText"] = search_text(doc["searchText"], value)


def add_japanese_summaries(documents: list[dict], root: Path) -> None:
    summaries = load_ja_summaries(root)
    manifest = root / "state" / "llm-news-ledger-manifest.json"
    strict = manifest.is_file() and json.loads(manifest.read_text(encoding="utf-8")).get("browser_summary_policy") == "ja_one_sentence_v1"
    legacy_path = root / "state" / "browser-summary-legacy-runs.json"
    legacy_runs = set(json.loads(legacy_path.read_text(encoding="utf-8"))) if legacy_path.is_file() else set()
    by_id = {d["id"]: d for d in documents}
    valid_keys = {d["path"] if d["kind"] != "run" else d["path"] + "#" + str(d["line"]) for d in documents}
    if set(summaries) - valid_keys:
        raise ValueError("Orphan Japanese summary: " + sorted(set(summaries) - valid_keys)[0])
    for doc in documents:
        if doc["kind"] == "run":
            continue
        inline = doc.pop("_summary_ja", None)
        apply_ja_summary(doc, inline if inline is not None else summaries.get(doc["path"]), strict)
    for doc in documents:
        if doc["kind"] != "run":
            continue
        inline = doc["detail"].get("summary_ja")
        saved = summaries.get(doc["path"] + "#" + str(doc["line"]))
        if inline is not None or saved is not None:
            apply_ja_summary(doc, inline if inline is not None else saved, strict)
            continue
        if strict and doc["path"] not in legacy_runs:
            raise ValueError("Missing Japanese summary for new run event: " + doc["id"])
        # Historical decisions must not inherit later facts as if they were known on that date.
        label = RUN_LABELS.get(doc["status"], "判定記録")
        related = by_id.get(doc.get("relatedTopicId"), {})
        if related.get("summaryJa"):
            value = related["summaryJa"]
            doc["summaryContext"] = label + "・関連トピックの現在の概要（当時の差分ではありません）"
        else:
            key = doc["topicKey"]
            value = ("対象「" + key + "」について「" + label + "」と記録しています。" if key
                     else "この実行では「" + label + "」の記録が作成されています。")
            doc["summaryContext"] = "実行ログの判定概要（個別の根拠は原文）"
        apply_ja_summary(doc, value, strict)


def build_catalog(root: Path = ROOT) -> dict:
    coverage = validate_coverage(root)
    topics = [topic(path, root) for path in sorted((root / "topics").rglob("*.json"))]
    topic_index = {entry["topicKey"]: entry for entry in topics}
    if len(topic_index) != len(topics):
        raise ValueError("Duplicate canonical topic keys")
    runs = []
    for path in sorted((root / "runs").rglob("*.jsonl")):
        runs.extend(run_events(path, root, topic_index))
    reports = [article(p, root, "report") for p in sorted((root / "reports").rglob("*.md"))]
    references = list(sorted((root / "okf").rglob("*.md")))
    ledger = root / "state" / "llm-news-ledger.md"
    if ledger.is_file():
        references.append(ledger)
    guides = [article(p, root, "reference") for p in references]
    documents = topics + runs + reports + guides
    add_japanese_summaries(documents, root)
    return {
        "schemaVersion": 1,
        "coverage": coverage,
        "generatedAt": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
        "counts": {"topics": len(topics), "runs": len(runs), "reports": len(reports), "references": len(guides), "total": len(documents)},
        "years": sorted({item["year"] for item in documents if item["year"]}, reverse=True),
        "documents": documents
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, default=ROOT / "site" / "catalog.json")
    opts = parser.parse_args()
    data = build_catalog()
    opts.output.parent.mkdir(parents=True, exist_ok=True)
    opts.output.write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8")
    print("Catalog:", data["counts"])


if __name__ == "__main__":
    main()
