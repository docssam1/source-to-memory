---
name: source-to-memory
description: Build and use an OCR-free evidence memory for large private source collections. Use when Codex must recall prior projects, books, manuals, videos, tests, research, decisions, or handover notes without loading the full corpus; locate exact verified pages, slides, timestamps, cells, or code lines; detect stale or conflicting evidence; or maintain a reusable source index while keeping copyrighted and sensitive originals outside public repositories.
---

# Source to Memory

Route work to exact evidence instead of treating extracted text as memory.

## Route a request

1. Locate the nearest repository catalog. Do not open originals yet:

```bash
python scripts/source_memory.py locate --start .
```

2. Query metadata only:

```bash
python scripts/source_memory.py query path/to/source-memory.json "request terms" --limit 5
```

3. Prefer `verified` records and exact locators. Treat OCR, filenames, and draft notes only as discovery hints.
   Use `query` to see historical or negative decisions. `bundle` excludes non-verified records by default; use `--include-nonverified` only for an explicit audit, never as release evidence.
4. Read the smallest sufficient evidence set in this order:
   - current audit, test, answer, or decision record
   - exact page, slide, timestamp, sheet cell, or code line
   - surrounding original section only when the locator is insufficient
5. Report conflicts, stale fingerprints, missing evidence, and any inference. Never silently promote a draft to fact.

## Build or update a memory

Read [catalog-schema.md](references/catalog-schema.md) before editing a catalog and [routing-policy.md](references/routing-policy.md) when sources are private, copyrighted, conflicting, or frequently revised.

Create a catalog and register originals by identity only:

```bash
python scripts/source_memory.py init source-memory.json --name "Project sources" --root "D:/private/source"
python scripts/source_memory.py add-source source-memory.json "D:/private/source/manual.pdf" --id manual-v1 --title "Manual v1" --kind pdf --sensitivity private
```

For repository-specific memory, prefer `.source-memory/source-memory.json` at the repository root. Keep catalogs separate between repositories so evidence and decisions cannot leak across projects. The globally installed skill can route every repository without copying the skill into each one.

Add a human-verified evidence locator. A pointer does not copy source content:

```bash
python scripts/source_memory.py add-record source-memory.json \
  --id manual.approval-flow --title "Approval flow" --summary "Current approval sequence" \
  --tag approval --tag operations --status verified \
  --pointer "manual-v1|source|p. 18, table 2|Verified against the original page"
```

Run integrity checks after every update:

```bash
python scripts/source_memory.py check source-memory.json
python scripts/source_memory.py refresh source-memory.json
```

Use `refresh --write` only after reviewing changed fingerprints. Changed, missing, or explicitly replaced sources automatically mark dependent non-historical records `stale`; recheck their exact locators before restoring `verified`. Default bundles independently recheck referenced source fingerprints and lock records whose evidence files disappeared or changed.

## Evidence rules

- Store metadata, provenance, fingerprints, and locators. Do not store full text, OCR dumps, page images, binary blobs, or long excerpts in a catalog.
- Require at least one evidence pointer for every `verified` record.
- Use stable locators: page plus item label, slide plus shape, timestamp range, sheet plus cell range, or file plus line/symbol.
- Keep originals in private storage. A public skill or catalog must not contain copyrighted source pages or private absolute paths.
- Treat `check --public` as a heuristic screen for sensitivity, cross-platform absolute paths, identifiers, likely tokens, and forbidden payloads. A human publication review is still required.
- Use OCR only as an optional locator outside this workflow; never accept OCR as proof.
- Recheck evidence when a source fingerprint changes.
- Keep domain-specific conclusions in separate catalogs. Keep this skill generic.

## Retrieval discipline

- Query before reading.
- Load one record at a time.
- Stop when the request is supported.
- Compare independent evidence for answers, safety-critical claims, or disputed facts.
- Preserve a negative decision such as `excluded`, `not applicable`, or `superseded` so future sessions do not repeat rejected work.
- Never infer that an unindexed source does not exist.

## Failure handling

- If no record matches, search catalog titles, aliases, and tags before opening originals.
- If a pointer is broken, mark the record `stale`; do not guess a replacement.
- If sources disagree, preserve both pointers and add a decision or audit record.
- If the exact locator is unknown, keep the record `draft` until a human or deterministic check verifies it.
