# Pipeline ledger

The ledger records process state and evidence references. It does not archive source content.

## File location

Use `.evidence-pipeline/pipeline.json` in a project repository unless local policy requires another private location.

## Minimal shape

```json
{
  "version": 1,
  "task": {
    "id": "course-unit-audit",
    "title": "Course unit audit",
    "domain": "math",
    "objective": "Release only source-matched, independently verified items",
    "learner_stage": "Grade 3",
    "release_authority": "curriculum-lead",
    "updated": "2026-08-30",
    "gate_set_version": "1",
    "validator_version": "pipeline-gate-v2"
  },
  "source_memory": "../.source-memory/source-memory.json",
  "items": [
    {
      "id": "unit-01-item-03",
      "title": "Item 3",
      "work_key": "a stable hash from the work-key command",
      "work_status": "pending",
      "evidence_status": "draft",
      "release_status": "locked",
      "owner": "lead",
      "source_records": ["book.unit01.item03"],
      "reason": "",
      "claims": [
        {
          "id": "answer",
          "contract": "single-value",
          "verifier": "independent enumeration",
          "evidence": []
        }
      ],
      "gates": [
        {
          "id": "source-shape",
          "required": true,
          "status": "pending",
          "evidence": []
        },
        {
          "id": "learner-fit",
          "required": true,
          "status": "pending",
          "evidence": []
        }
      ]
    }
  ]
}
```

Evidence entries use `role`, `locator`, and optional `note`. Roles are `source`, `answer`, `audit`, `test`, `render`, `decision`, `deployment`, `code`, or `note`. A `decision` entry also requires `actor`; approval counts only when that actor matches `task.release_authority` and is not the item owner, using normalized case-insensitive identity comparison.

A passed `learner-fit` gate needs at least one `audit` or `test` entry with the exact task stage and the required review dimensions:

```json
{
  "role": "audit",
  "locator": "audit:learner-fit-grade-3-v1",
  "learner_stage": "Grade 3",
  "criteria": [
    "language",
    "representations",
    "prerequisites",
    "reasoning-load",
    "response-mode"
  ]
}
```

The validator checks that these fields are present and aligned. The cited audit or test must still contain the real level analysis; the field names alone do not prove appropriateness.

## Progressive construction items

When an item's concept is taught by constructing a procedure in order, add these fields:

```json
{
  "instructional_mode": "progressive-construction",
  "delivery_surfaces": ["interactive", "learner-print", "answer-key-print"],
  "requires_response": true,
  "contains_answer_steps": true,
  "has_automated_checks": true,
  "audio_role": "support"
}
```

Allowed surfaces are `interactive`, `learner-print`, `instruction-print`, and `answer-key-print`. Allowed audio roles are `none`, `support`, and `learning-target`. The last value is intentional: pronunciation, listening, and prosody lessons may teach or assess audio itself.

Progressive items always require `instructional-sequence`, `representation-fidelity`, `attention`, and `render-surfaces` gates. The validator adds conditional requirements:

- `interactive` requires `playback-controls`.
- `instruction-print` or `answer-key-print` requires `final-still`.
- `learner-print` requires `answer-visibility`; it does not require an answer-bearing final still.
- `requires_response: true` requires `answer-contract`; interactive response tasks also require `answer-visibility` so hints and worked steps cannot appear before the authorized point.
- `contains_answer_steps: true` requires `answer-contract` even when the learner does not respond. Interactive worked solutions also require `answer-visibility` and an explicit unlock policy.
- `has_automated_checks: true` requires `negative-control`. A wholly human-reviewed artifact records `false` and does not fabricate test evidence.
- `audio_role: support` or `learning-target` requires `language-audio-alignment`.

The gates must be required, and a passed gate must carry evidence of the relevant type. Read [progressive-concept-lessons.md](progressive-concept-lessons.md) for the pedagogical and render contract. Keep source locators and reproducing seeds in the private ledger; public scenes receive only reviewed public-safe values.

## Commands

```bash
python scripts/pipeline_gate.py init .evidence-pipeline/pipeline.json --id course-unit-audit --title "Course unit audit" --domain math --objective "Release verified items" --learner-stage "Grade 3" --release-authority "curriculum-lead"
python scripts/pipeline_gate.py check .evidence-pipeline/pipeline.json
python scripts/pipeline_gate.py check .evidence-pipeline/pipeline.json --public
python scripts/pipeline_gate.py summary .evidence-pipeline/pipeline.json
python scripts/pipeline_gate.py work-key --objective "Build geometry items" --domain math --learner-stage "Grade 3" --release-authority "curriculum-lead" --approval-boundary "Curriculum lead approves publication" --definition-of-done "Source, answer, learner-fit, and render gates pass" --authorized-action "Edit worksheet files" --repository "owner/repo" --module "geometry" --source "book:p.2" --source "answer:p.1"
```

`check --public` rejects private absolute paths, likely credentials, and forbidden payload keys. It is a heuristic screen, not publication approval or a guarantee that every title, note, answer, or identifier is authorized for release.

## State axes and promotion rules

- Work: `pending`, `in-progress`, `complete`, `blocked`.
- Evidence: `draft`, `verified`, `conflict`, `stale`, `superseded`, `excluded`.
- Release: `locked`, `eligible`, `approved`, `published`, `revoked`.
- Gate: `pending`, `pass`, `fail`, `blocked`, `skipped`. A required gate cannot be skipped for release.
- A passed gate needs non-note evidence.
- Every verified or releasable learner-facing item needs a required `learner-fit` gate backed by `audit` or `test` evidence for the exact recorded `task.learner_stage` and all five required review dimensions.
- Evidence `verified` needs every required gate to pass and at least one supported claim or passed source gate.
- Release `eligible`, `approved`, or `published` needs complete work, verified evidence, and every required gate passed.
- `approved` needs explicit `decision` evidence whose `actor` matches `task.release_authority` and differs from the item `owner`. An `answer` proves correctness but never grants publication authority. `published` also needs deployment/delivery evidence.
- Blocked, conflicting, stale, excluded, superseded, or revoked states need a reason and cannot be release-eligible.
- A source or validator change invalidates dependent gates: set evidence to `stale`, release to `locked`, and rerun affected checks.

Every item needs a unique `work_key`. Derive it with the `work-key` command from the task contract (domain, objective, learner stage, release authority, authoring mode where applicable, instructional mode, delivery surfaces, response and answer-step policy, audio role, automated-check policy, exclusions, authorized actions, approval boundary, and definition of done), case-preserved repository and source identities, affected module, and gate-set version. English and language work keys require `--authoring-mode`. Progressive work keys should pass `--instructional-mode progressive-construction` plus the matching `--delivery-surface`, `--requires-response`, `--contains-answer-steps`, `--audio-role`, and `--has-automated-checks` values. A duplicate key fails validation instead of silently creating parallel work.
