# Validate the pipeline itself

This skill is a fallible operating policy, not an authority. Its rules can become outdated, over-block valid work, miss errors, or encode one project's assumptions as universal truth.

## Version the decision system

Record the skill revision, ledger schema version, gate-set version, validator version, and relevant domain-contract revision with every audited batch. A rule, rubric, renderer, or validator change stales only the dependent evidence but must trigger its targeted regressions.

## Test both directions

Use four fixture classes:

- positive cases that must pass
- negative cases that must fail
- ambiguous or incomplete cases that must remain blocked
- previously fixed regressions that must never return

Include authorized real-world samples as well as synthetic fixtures. Keep a holdout set that the implementer did not use while writing the rule. Measure false acceptance and false rejection; a high pass count alone is not quality evidence.

## Review independently

The author of a rule cannot be its only verifier. Give an independent reviewer the task contract, fixtures, expected gate behavior, and candidate skill, but not the author's confidence statement. Review domain validity, security, privacy, portability, installation, failure behavior, and whether the skill overclaims what a checker can prove.

## Release conservatively

Before publishing a skill revision:

1. Validate Agent Skills structure and relative links.
2. Run unit and integration tests on supported operating systems.
3. Exercise installers in isolated destinations, including update and rollback.
4. Run public-data heuristics and a manual privacy, copyright, and secret review.
5. Pilot math, English, and science tasks with at least one pass, fail, and blocked case.
6. Record known limitations and the exact independent review evidence.
7. Keep a rollback point and do not delete the last known-good revision.

A green test suite proves only the tested contracts. It does not prove that every source is correct, every learning item is valid, or every publication is authorized.
