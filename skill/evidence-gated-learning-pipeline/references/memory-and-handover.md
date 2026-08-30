# Memory and handover

Use this reference when work spans sessions, agents, machines, or private source collections.

## Keep four layers separate

1. **Originals:** authorized books, PDFs, media, datasets, repositories, and answer material.
2. **Evidence memory:** source identity, fingerprint, concise verified decisions, and exact locators. Use `source-to-memory` when available.
3. **Pipeline ledger:** current work items, gates, owners, failures, blockers, and approval state.
4. **Public artifact:** only content that is authorized for publication.

Do not copy originals into memory or a public repository. Do not treat a catalog or ledger as an access-control system.

## Trust order

1. Current deterministic test or independent audit
2. Exact source locator with matching identity/fingerprint
3. Current approved answer, rubric, specification, or decision
4. Draft audit or current handover
5. Old chat summary, filename, OCR, or search hint

When evidence conflicts, preserve both pointers and create a decision record. Do not silently overwrite history.

## Checkpoint contract

A continuation note should state:

- authoritative task and explicit exclusions
- exact workspace and repository state without publishing private paths
- current branch/commit and whether changes are uncommitted
- source catalog and relevant record IDs
- completed artifacts and gate evidence
- `pending`, `locked`, `excluded`, and `superseded` items with reasons
- exact next action and verification commands
- external actions already taken and actions still requiring approval
- budget or stopping condition

Update the checkpoint after a meaningful verified batch, before switching agents, and before a known context or token limit. Verify current state rather than copying stale commit IDs from an older note.

## Avoid repeated work

- Query prior decisions before reopening a large original.
- Preserve negative decisions and failed approaches with evidence.
- Use stable item IDs across the catalog, ledger, tests, and reports.
- Mark dependent records stale when a source fingerprint changes.
- Do not run the same extraction or audit again unless its inputs, checker, or acceptance gate changed.
