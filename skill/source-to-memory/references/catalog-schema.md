# Catalog schema

`source-memory.json` is a routing graph, not a content archive.

## Top level

```json
{
  "version": 1,
  "name": "Project sources",
  "root": "D:/private/source",
  "updated": "2026-08-15",
  "sources": [],
  "records": []
}
```

- `root`: optional private source root. Keep it relative or replace it before publishing a catalog.
- `sources`: file identity and provenance only.
- `records`: searchable conclusions and exact evidence pointers.

## Source

```json
{
  "id": "manual-v1",
  "title": "Manual v1",
  "path": "manual.pdf",
  "kind": "pdf",
  "sensitivity": "private",
  "sha256": "...",
  "size": 123456,
  "mtime_ns": 1770000000000000000
}
```

Allowed sensitivity values: `private`, `internal`, `public`.

## Record

```json
{
  "id": "manual.approval-flow",
  "title": "Approval flow",
  "aliases": ["승인 절차"],
  "tags": ["operations", "approval"],
  "summary": "Current approval sequence",
  "status": "verified",
  "sensitivity": "private",
  "updated": "2026-08-15",
  "pointers": [
    {
      "source_id": "manual-v1",
      "role": "source",
      "locator": "p. 18, table 2",
      "note": "Verified against the original page"
    }
  ]
}
```

Allowed status values: `verified`, `draft`, `stale`, `superseded`, `excluded`.

Evidence roles: `source`, `answer`, `audit`, `decision`, `render`, `test`, `code`, `note`. A verified record needs at least one role other than `note`.

## Forbidden payloads

Do not add fields named `content`, `raw_text`, `full_text`, `ocr_text`, `excerpt`, `page_image`, `base64`, `blob`, or `binary`. The checker rejects them anywhere in the catalog.

Keep summaries short and paraphrased. Store copyrighted or sensitive originals outside the catalog and outside public repositories.
