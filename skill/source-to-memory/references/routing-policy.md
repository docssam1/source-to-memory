# Routing policy

## Layers

1. **Router**: this skill and its deterministic script.
2. **Catalog**: short metadata, source fingerprints, decisions, and locators.
3. **Derived evidence**: audits, answer checks, test output, and handover notes.
4. **Originals**: private books, PDFs, images, videos, spreadsheets, and repositories.

Keep layers separate. The router is reusable; catalogs are domain-specific; originals remain at their authorized location.

## Trust order

1. Current deterministic test or independently verified audit
2. Exact original locator with a matching fingerprint
3. Current answer key or recorded decision
4. Draft note or handover statement
5. Filename, search result, or OCR hint

Lower-ranked material may locate evidence but must not override higher-ranked evidence without a new audit.

## No-OCR memory

Source to Memory never needs OCR to identify or route a source. It uses:

- stable source IDs
- SHA-256 file fingerprints
- human-verified page, slide, timestamp, cell, symbol, or line locators
- aliases and tags written as metadata
- explicit verification status and evidence role

For scanned sources, inspect the rendered original only when a record points to it. If OCR is used by another tool, treat its output as an unverified search hint and do not store the OCR dump in the catalog.

## Copyright and privacy

- Do not commit private absolute paths, source pages, screenshots, PDFs, transcripts, or answer keys to a public repository.
- Publish a redacted catalog only after replacing private roots and removing sensitive titles or notes.
- Store only the minimum paraphrase needed for routing.
- Keep access control at the original storage layer; a catalog is not an authorization mechanism.

## Updating

- Recompute fingerprints after a source changes.
- Mark dependent records `stale` until exact locators are rechecked.
- Preserve superseded and excluded decisions so another session does not recreate rejected work.
- Resolve conflicts with a new audit or decision record rather than overwriting history.
