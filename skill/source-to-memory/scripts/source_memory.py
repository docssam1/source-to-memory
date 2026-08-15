#!/usr/bin/env python3
"""OCR-free source identity, evidence routing, and integrity checks."""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
import unicodedata
from datetime import date
from pathlib import Path
from typing import Any


STATUSES = {"verified", "draft", "stale", "superseded", "excluded"}
SENSITIVITIES = {"private", "internal", "public"}
EVIDENCE_ROLES = {"source", "answer", "audit", "decision", "render", "test", "code"}
ALL_ROLES = EVIDENCE_ROLES | {"note"}
FORBIDDEN_FIELDS = {
    "content", "raw_text", "full_text", "ocr_text", "excerpt",
    "page_image", "base64", "blob", "binary",
}


def today() -> str:
    return date.today().isoformat()


def load_catalog(path: Path) -> dict[str, Any]:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError as exc:
        raise ValueError(f"catalog not found: {path}") from exc
    except json.JSONDecodeError as exc:
        raise ValueError(f"invalid JSON at line {exc.lineno}: {exc.msg}") from exc
    if not isinstance(data, dict):
        raise ValueError("catalog root must be an object")
    return data


def save_catalog(path: Path, data: dict[str, Any]) -> None:
    data["updated"] = today()
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_suffix(path.suffix + ".tmp")
    temp.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    temp.replace(path)


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def fingerprint(path: Path) -> dict[str, Any]:
    stat = path.stat()
    return {"sha256": sha256_file(path), "size": stat.st_size, "mtime_ns": stat.st_mtime_ns}


def resolve_root(catalog_path: Path, catalog: dict[str, Any]) -> Path:
    root = str(catalog.get("root", "")).strip()
    if not root:
        return catalog_path.parent.resolve()
    candidate = Path(root).expanduser()
    if not candidate.is_absolute():
        candidate = catalog_path.parent / candidate
    return candidate.resolve()


def resolve_source(catalog_path: Path, catalog: dict[str, Any], source: dict[str, Any]) -> Path:
    value = Path(str(source.get("path", ""))).expanduser()
    if value.is_absolute():
        return value.resolve()
    return (resolve_root(catalog_path, catalog) / value).resolve()


def normalized(value: Any) -> str:
    return unicodedata.normalize("NFKC", str(value)).casefold().strip()


def terms(value: Any) -> set[str]:
    words = re.findall(r"[0-9a-zA-Z가-힣]+", normalized(value))
    result = set(words)
    for word in words:
        if re.search(r"[가-힣]", word) and len(word) > 2:
            result.update(word[index:index + 2] for index in range(len(word) - 1))
    return result


def record_score(record: dict[str, Any], query: str) -> float:
    query_norm = normalized(query)
    query_terms = terms(query)
    if not query_terms:
        return 0.0
    fields = (
        (record.get("title", ""), 9.0),
        (" ".join(map(str, record.get("aliases", []))), 7.0),
        (" ".join(map(str, record.get("tags", []))), 5.0),
        (record.get("id", ""), 3.0),
        (record.get("summary", ""), 2.0),
    )
    score = 0.0
    for value, weight in fields:
        value_norm = normalized(value)
        overlap = query_terms & terms(value_norm)
        score += len(overlap) * weight
        if query_norm and query_norm in value_norm:
            score += weight * 2
    status = record.get("status")
    if status == "verified":
        score *= 1.15
    elif status in {"stale", "superseded", "excluded"}:
        score *= 0.35
    return round(score, 3)


def ranked_records(catalog: dict[str, Any], query: str, limit: int) -> list[dict[str, Any]]:
    ranked = []
    for record in catalog.get("records", []):
        if not isinstance(record, dict):
            continue
        score = record_score(record, query)
        if score > 0:
            ranked.append({"score": score, **record})
    ranked.sort(key=lambda item: (-item["score"], normalized(item.get("id", ""))))
    return ranked[:limit]


def forbidden_paths(value: Any, prefix: str = "$") -> list[str]:
    found: list[str] = []
    if isinstance(value, dict):
        for key, child in value.items():
            child_path = f"{prefix}.{key}"
            if normalized(key) in FORBIDDEN_FIELDS:
                found.append(child_path)
            found.extend(forbidden_paths(child, child_path))
    elif isinstance(value, list):
        for index, child in enumerate(value):
            found.extend(forbidden_paths(child, f"{prefix}[{index}]"))
    return found


def validate(catalog_path: Path, catalog: dict[str, Any], check_files: bool, public: bool) -> list[str]:
    errors: list[str] = []
    if catalog.get("version") != 1:
        errors.append("$.version must be 1")
    if not str(catalog.get("name", "")).strip():
        errors.append("$.name is required")
    if not isinstance(catalog.get("sources"), list):
        errors.append("$.sources must be an array")
    if not isinstance(catalog.get("records"), list):
        errors.append("$.records must be an array")
    errors.extend(f"forbidden payload field: {path}" for path in forbidden_paths(catalog))

    source_ids: set[str] = set()
    sources_by_id: dict[str, dict[str, Any]] = {}
    for index, source in enumerate(catalog.get("sources", [])):
        base = f"$.sources[{index}]"
        if not isinstance(source, dict):
            errors.append(f"{base} must be an object")
            continue
        source_id = str(source.get("id", "")).strip()
        if not source_id:
            errors.append(f"{base}.id is required")
        elif source_id in source_ids:
            errors.append(f"duplicate source id: {source_id}")
        source_ids.add(source_id)
        sources_by_id[source_id] = source
        if source.get("sensitivity") not in SENSITIVITIES:
            errors.append(f"{base}.sensitivity is invalid")
        if not str(source.get("path", "")).strip():
            errors.append(f"{base}.path is required")
        digest = str(source.get("sha256", ""))
        if not re.fullmatch(r"[0-9a-f]{64}", digest):
            errors.append(f"{base}.sha256 must be a SHA-256 hex digest")
        if public:
            if Path(str(source.get("path", ""))).is_absolute():
                errors.append(f"{base}.path exposes an absolute path in public mode")
            if source.get("sensitivity") != "public":
                errors.append(f"{base} is not public")
        if check_files and source_id and str(source.get("path", "")).strip():
            actual_path = resolve_source(catalog_path, catalog, source)
            if not actual_path.is_file():
                errors.append(f"missing source: {source_id} -> {actual_path}")
            elif digest and sha256_file(actual_path) != digest:
                errors.append(f"fingerprint changed: {source_id}")

    record_ids: set[str] = set()
    for index, record in enumerate(catalog.get("records", [])):
        base = f"$.records[{index}]"
        if not isinstance(record, dict):
            errors.append(f"{base} must be an object")
            continue
        record_id = str(record.get("id", "")).strip()
        if not record_id:
            errors.append(f"{base}.id is required")
        elif record_id in record_ids:
            errors.append(f"duplicate record id: {record_id}")
        record_ids.add(record_id)
        if not str(record.get("title", "")).strip():
            errors.append(f"{base}.title is required")
        if len(str(record.get("summary", ""))) > 500:
            errors.append(f"{base}.summary exceeds 500 characters")
        if record.get("status") not in STATUSES:
            errors.append(f"{base}.status is invalid")
        if record.get("sensitivity") not in SENSITIVITIES:
            errors.append(f"{base}.sensitivity is invalid")
        if public and record.get("sensitivity") != "public":
            errors.append(f"{base} is not public")
        pointers = record.get("pointers", [])
        if not isinstance(pointers, list):
            errors.append(f"{base}.pointers must be an array")
            continue
        evidence_count = 0
        for pointer_index, pointer in enumerate(pointers):
            pointer_base = f"{base}.pointers[{pointer_index}]"
            if not isinstance(pointer, dict):
                errors.append(f"{pointer_base} must be an object")
                continue
            source_id = str(pointer.get("source_id", ""))
            if source_id not in sources_by_id:
                errors.append(f"{pointer_base}.source_id is unknown: {source_id}")
            role = pointer.get("role")
            if role not in ALL_ROLES:
                errors.append(f"{pointer_base}.role is invalid")
            if role in EVIDENCE_ROLES:
                evidence_count += 1
            if not str(pointer.get("locator", "")).strip():
                errors.append(f"{pointer_base}.locator is required")
        if record.get("status") == "verified" and evidence_count == 0:
            errors.append(f"{base} is verified without an evidence pointer")

    if public and Path(str(catalog.get("root", ""))).is_absolute():
        errors.append("$.root exposes an absolute path in public mode")
    return errors


def source_map(catalog: dict[str, Any]) -> dict[str, dict[str, Any]]:
    return {str(item.get("id")): item for item in catalog.get("sources", []) if isinstance(item, dict)}


def command_init(args: argparse.Namespace) -> int:
    path = Path(args.catalog).resolve()
    if path.exists() and not args.force:
        raise ValueError(f"catalog already exists: {path}; use --force to replace")
    save_catalog(path, {
        "version": 1, "name": args.name, "root": args.root,
        "updated": today(), "sources": [], "records": [],
    })
    print(path)
    return 0


def command_locate(args: argparse.Namespace) -> int:
    start = Path(args.start).expanduser().resolve()
    if start.is_file():
        start = start.parent
    for directory in (start, *start.parents):
        for relative in (Path(".source-memory") / "source-memory.json", Path("source-memory.json")):
            candidate = directory / relative
            if candidate.is_file():
                print(candidate)
                return 0
    global_candidate = Path.home() / ".source-to-memory" / "source-memory.json"
    if global_candidate.is_file():
        print(global_candidate)
        return 0
    print("No source-memory.json found in this repository or the global fallback.", file=sys.stderr)
    return 1


def command_add_source(args: argparse.Namespace) -> int:
    catalog_path = Path(args.catalog).resolve()
    catalog = load_catalog(catalog_path)
    actual = Path(args.path).expanduser().resolve()
    if not actual.is_file():
        raise ValueError(f"source file not found: {actual}")
    stored_path = str(actual)
    root = resolve_root(catalog_path, catalog)
    try:
        stored_path = actual.relative_to(root).as_posix()
    except ValueError:
        pass
    item = {
        "id": args.id,
        "title": args.title,
        "path": stored_path,
        "kind": args.kind or actual.suffix.lower().lstrip(".") or "file",
        "sensitivity": args.sensitivity,
        **fingerprint(actual),
    }
    sources = catalog.setdefault("sources", [])
    existing = next((index for index, source in enumerate(sources) if source.get("id") == args.id), None)
    if existing is not None and not args.replace:
        raise ValueError(f"source id already exists: {args.id}; use --replace")
    if existing is None:
        sources.append(item)
    else:
        sources[existing] = item
    save_catalog(catalog_path, catalog)
    print(json.dumps(item, ensure_ascii=False, indent=2))
    return 0


def parse_pointer(value: str) -> dict[str, str]:
    parts = value.split("|", 3)
    if len(parts) != 4 or not all(part.strip() for part in parts[:3]):
        raise argparse.ArgumentTypeError("pointer must be SOURCE_ID|ROLE|LOCATOR|NOTE")
    return {
        "source_id": parts[0].strip(), "role": parts[1].strip(),
        "locator": parts[2].strip(), "note": parts[3].strip(),
    }


def command_add_record(args: argparse.Namespace) -> int:
    catalog_path = Path(args.catalog).resolve()
    catalog = load_catalog(catalog_path)
    known_sources = set(source_map(catalog))
    for pointer in args.pointer:
        if pointer["source_id"] not in known_sources:
            raise ValueError(f"unknown source id: {pointer['source_id']}")
        if pointer["role"] not in ALL_ROLES:
            raise ValueError(f"invalid evidence role: {pointer['role']}")
    if args.status == "verified" and not any(pointer["role"] in EVIDENCE_ROLES for pointer in args.pointer):
        raise ValueError("verified records require at least one evidence pointer")
    if len(args.summary) > 500:
        raise ValueError("summary must be 500 characters or fewer")
    item = {
        "id": args.id, "title": args.title, "aliases": args.alias,
        "tags": args.tag, "summary": args.summary, "status": args.status,
        "sensitivity": args.sensitivity, "updated": today(), "pointers": args.pointer,
    }
    records = catalog.setdefault("records", [])
    existing = next((index for index, record in enumerate(records) if record.get("id") == args.id), None)
    if existing is not None and not args.replace:
        raise ValueError(f"record id already exists: {args.id}; use --replace")
    if existing is None:
        records.append(item)
    else:
        records[existing] = item
    save_catalog(catalog_path, catalog)
    print(json.dumps(item, ensure_ascii=False, indent=2))
    return 0


def command_check(args: argparse.Namespace) -> int:
    path = Path(args.catalog).resolve()
    errors = validate(path, load_catalog(path), not args.skip_files, args.public)
    if errors:
        for error in errors:
            print(f"ERROR: {error}", file=sys.stderr)
        print(f"FAILED: {len(errors)} error(s)", file=sys.stderr)
        return 1
    print("OK: catalog structure, evidence, paths, and fingerprints are valid")
    return 0


def command_refresh(args: argparse.Namespace) -> int:
    catalog_path = Path(args.catalog).resolve()
    catalog = load_catalog(catalog_path)
    changes = 0
    missing = 0
    for source in catalog.get("sources", []):
        actual = resolve_source(catalog_path, catalog, source)
        if not actual.is_file():
            missing += 1
            print(f"MISSING {source.get('id')}: {actual}")
            continue
        current = fingerprint(actual)
        changed = [key for key, value in current.items() if source.get(key) != value]
        if changed:
            changes += 1
            print(f"CHANGED {source.get('id')}: {', '.join(changed)}")
            if args.write:
                source.update(current)
    if args.write and changes:
        save_catalog(catalog_path, catalog)
        print(f"UPDATED: {changes} fingerprint(s); dependent records still require review")
    elif not changes and not missing:
        print("OK: all fingerprints match")
    return 1 if missing else 0


def command_query(args: argparse.Namespace) -> int:
    catalog = load_catalog(Path(args.catalog).resolve())
    print(json.dumps(ranked_records(catalog, args.query, args.limit), ensure_ascii=False, indent=2))
    return 0


def command_bundle(args: argparse.Namespace) -> int:
    catalog = load_catalog(Path(args.catalog).resolve())
    sources = source_map(catalog)
    results = []
    for record in ranked_records(catalog, args.query, args.limit):
        pointers = []
        for pointer in record.get("pointers", [])[:args.max_pointers]:
            source = sources.get(str(pointer.get("source_id")), {})
            pointers.append({
                **pointer,
                "source_title": source.get("title"),
                "source_path": source.get("path"),
                "source_sha256": source.get("sha256"),
            })
        results.append({
            "id": record.get("id"), "title": record.get("title"),
            "status": record.get("status"), "score": record.get("score"),
            "summary": record.get("summary"), "pointers": pointers,
        })
    print(json.dumps({
        "query": args.query,
        "instruction": "Open only these exact locators; this bundle contains no source content.",
        "records": results,
    }, ensure_ascii=False, indent=2))
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    subparsers = parser.add_subparsers(dest="command", required=True)

    init = subparsers.add_parser("init", help="create an empty source memory catalog")
    init.add_argument("catalog")
    init.add_argument("--name", required=True)
    init.add_argument("--root", default="")
    init.add_argument("--force", action="store_true")
    init.set_defaults(func=command_init)

    locate = subparsers.add_parser("locate", help="find the nearest repository or global catalog")
    locate.add_argument("--start", default=".")
    locate.set_defaults(func=command_locate)

    add_source = subparsers.add_parser("add-source", help="register a source fingerprint without extracting content")
    add_source.add_argument("catalog")
    add_source.add_argument("path")
    add_source.add_argument("--id", required=True)
    add_source.add_argument("--title", required=True)
    add_source.add_argument("--kind", default="")
    add_source.add_argument("--sensitivity", choices=sorted(SENSITIVITIES), default="private")
    add_source.add_argument("--replace", action="store_true")
    add_source.set_defaults(func=command_add_source)

    add_record = subparsers.add_parser("add-record", help="add a searchable record with exact evidence locators")
    add_record.add_argument("catalog")
    add_record.add_argument("--id", required=True)
    add_record.add_argument("--title", required=True)
    add_record.add_argument("--summary", required=True)
    add_record.add_argument("--alias", action="append", default=[])
    add_record.add_argument("--tag", action="append", default=[])
    add_record.add_argument("--status", choices=sorted(STATUSES), default="draft")
    add_record.add_argument("--sensitivity", choices=sorted(SENSITIVITIES), default="private")
    add_record.add_argument("--pointer", action="append", type=parse_pointer, default=[])
    add_record.add_argument("--replace", action="store_true")
    add_record.set_defaults(func=command_add_record)

    check = subparsers.add_parser("check", help="validate schema, evidence, paths, and fingerprints")
    check.add_argument("catalog")
    check.add_argument("--skip-files", action="store_true")
    check.add_argument("--public", action="store_true", help="also reject private metadata and absolute paths")
    check.set_defaults(func=command_check)

    refresh = subparsers.add_parser("refresh", help="detect changed source fingerprints")
    refresh.add_argument("catalog")
    refresh.add_argument("--write", action="store_true")
    refresh.set_defaults(func=command_refresh)

    query = subparsers.add_parser("query", help="rank catalog records without opening source files")
    query.add_argument("catalog")
    query.add_argument("query")
    query.add_argument("--limit", type=int, default=5)
    query.set_defaults(func=command_query)

    bundle = subparsers.add_parser("bundle", help="emit a bounded retrieval plan without source content")
    bundle.add_argument("catalog")
    bundle.add_argument("query")
    bundle.add_argument("--limit", type=int, default=3)
    bundle.add_argument("--max-pointers", type=int, default=3)
    bundle.set_defaults(func=command_bundle)
    return parser


def main() -> int:
    try:
        args = build_parser().parse_args()
        return int(args.func(args))
    except (OSError, ValueError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
