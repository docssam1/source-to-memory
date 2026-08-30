# Independent review record: 2026-08-30

This record describes checks against the candidate skill pack. It is evidence of a bounded review, not a claim that every future educational artifact is correct.

## Review design

- A throughput-tier reviewer received math, English, science, and positive-control scenarios without the implementer's confidence statement.
- A judgment-tier reviewer then audited source invalidation, release authority, duplicate-work identity, installers, public-data heuristics, documentation, and the skill's own qualification claims.
- The policy boundary set is stored in `tests/fixtures/domain-holdout.json` and includes pass, fail, and blocked outcomes for every domain. It is a reviewer classification set, not an executable proof of domain correctness; validator behavior is exercised separately in `tests/test_pipeline_gate.py`.

## Error found by the holdout

The first English policy over-blocked lawful new passage creation when a protected original was unavailable. The policy now locks only reconstruction or unsupported source-fidelity claims. Independently authored clean-room passages remain allowed when the task permits new content, and they require explicit authorship mode plus grade and proficiency review.

## Release blockers found and corrected

1. Changed, replaced, or missing source files could leave dependent records verified.
2. A release decision could be supplied by the item's own owner, and source-record IDs were not resolved against current source fingerprints.
3. Duplicate-work identity omitted learner stage and other task-contract boundaries and case-folded source identities.
4. A POSIX copy failure could be masked during installation.
5. Embedded local paths, credentials, and case-variant forbidden payload fields could escape the public heuristic.

Regression tests now cover these paths. CI additionally performs real isolated installs and complete replacements on Windows, macOS, and Linux, plus a forced POSIX copy failure that must preserve the previous installation.

## Final adversarial re-review

A second judgment-tier pass found three additional release blockers: case-variant self-approval, verified source records with empty locators, and malformed verified records entering a default retrieval bundle. It also found that a learner-fit locator could be unrelated to the recorded learner stage and that uppercase token prefixes escaped the heuristic.

The candidate now:

- compares owner, approver, and release-authority identities after Unicode, whitespace, and case normalization
- rejects empty or invalid locators in referenced source-memory records
- validates the catalog structure before producing a default bundle
- requires learner-fit evidence to repeat the exact task learner stage and cover language, representations, prerequisites, reasoning load, and response mode
- detects token prefixes case-insensitively
- allows lawful `newly-authored` English passages without original-source records while still requiring rights and learner-fit gates

The independent re-review returned **GO** with no remaining P0 or P1 findings. At that checkpoint, 52 local regression tests, both skill-structure checks, PowerShell install/replacement, and POSIX copy-failure rollback passed. Remote CI remained pending until the candidate was committed and pushed.

The first remote run then exposed a Windows code-page failure while the CLI printed Korean JSON on an English runner. Domain and validator checks had passed, but the cross-platform CLI flow had not. Both CLIs now configure UTF-8 output, CI enables Python UTF-8 mode, and the Korean CLI regression deliberately starts the child process with ASCII output requested to verify that the CLI corrects it. A later green remote run is required before treating the pushed revision as qualified.

## Remaining limits

- The domain holdout is small and contract-focused; it does not estimate accuracy across every curriculum, language variety, or scientific topic.
- Public-data scanning is heuristic and still requires human review.
- A passed `learner-fit` gate is only as strong as its cited rubric and reviewer.
- The generated hero image is project artwork; the repository does not use it as factual or verification evidence.
