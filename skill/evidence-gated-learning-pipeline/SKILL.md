---
name: evidence-gated-learning-pipeline
description: Run a source-grounded, evidence-gated agent pipeline for learning content, assessments, curricula, and reference-driven educational products. Use when work needs duplicate-work detection, skill discovery, model or agent routing, provenance-aware memory, independent verification, explicit release states, or resumable handovers across mathematics, English, science, and related learning workflows.
---

# Evidence Gated Learning Pipeline

Turn a task into a chain of evidence-bearing stages. Preserve the user's requested outcome; strengthen how it is produced and verified.

## Start with the task contract

Record the outcome, learner age or grade, proficiency and curriculum stage, prerequisite knowledge, supplied sources, exclusions, authorized actions, approval boundary, and definition of done. Do not let delegation, optimization, or a reference implementation redefine the task.

Identify protected inputs before work begins. Source files, answer keys, student data, credentials, and unpublished materials stay at their authorized location.

## Prevent duplicate work

Before proposing a new implementation, inspect the current repository, worktree, Git history, task ledgers, handovers, installed skills, and source-memory catalog for the same capability and its aliases. Reuse or continue current verified work instead of creating a competing copy.

If a genuine capability gap remains, first identify suitable installed skills. Only then search authoritative registries, official documentation, and reputable public repositories. Compare fit, overlap, license, permissions, dependencies, maintenance, and security. Recommend candidates before installing or copying them; external code or skills require user authorization and license compliance.

Read [discovery-and-dedup.md](references/discovery-and-dedup.md) for the preflight and work-key contract.

## Route evidence before production

Use the nearest `source-to-memory` catalog when that skill is installed. Query metadata first, prefer verified records and exact locators, and open only the smallest sufficient source fragment. Treat OCR, filenames, search snippets, and old handovers as discovery hints rather than proof.

If no catalog exists, create a short evidence map containing source identity, fingerprint when practical, exact locator, sensitivity, and verification state. Never use absence from an index as proof that a source does not exist.

Read [memory-and-handover.md](references/memory-and-handover.md) when sources are private, work spans sessions, or another agent must continue it.

## Route work by risk

Use capability tiers rather than one model for everything:

- **Judgment tier:** source interpretation, taxonomy, answer semantics, ambiguity, safety, and final approval.
- **Integration tier:** cross-file implementation, reconciliation, and broad regression review.
- **Throughput tier:** bounded extraction, generation, enumeration, formatting, and browser or print repetitions with deterministic checks.

Read [model-routing.md](references/model-routing.md) for the current Codex mapping and downgrade rules. Model names are mappings, not requirements. Do not downgrade the source decision or independent approval merely to save tokens.

Keep the critical path with the lead. Delegate only independent work with explicit inputs, outputs, write scope, and evidence. Avoid overlapping file ownership. An implementer cannot be the sole approver of its own work.

## Build the gate matrix

Select only gates that matter to the task. Each required gate needs a verification method, pass condition, and evidence locator.

Common gates:

- source and scope fidelity
- factual or mathematical correctness
- answer or claim determinacy and observability: the supplied evidence must determine the contracted result
- audience and level fit
- instructional sequence and representation fidelity when the order of a procedure is the lesson
- distractor, rubric, or explanation quality
- visual, interaction, accessibility, mobile, and print behavior
- privacy, copyright, security, and deployment state
- regression safety and handover completeness

Every verified learner-facing item must include a required gate with the stable ID `learner-fit`. Its audit or test evidence must repeat the exact task `learner_stage` and record the criteria `language`, `representations`, `prerequisites`, `reasoning-load`, and `response-mode`; add safety or supervision where relevant. A general statement such as "appropriate for children" or an unrelated audit locator is not evidence.

Use the smallest sufficient implementation: reuse existing code, standard tools, native platform features, and installed dependencies before adding new machinery. Never remove provenance, validation, error handling, security, accessibility, or required tests merely to reduce code.

For a reusable ledger, read [pipeline-ledger.md](references/pipeline-ledger.md) and use `scripts/pipeline_gate.py`.

## Apply the domain contract

Read only the relevant reference:

- Mathematics or quantitative reasoning: [math.md](references/math.md)
- English, reading, vocabulary, writing, or language assessment: [english.md](references/english.md)
- Science, experiments, diagrams, models, or evidence-based explanations: [science.md](references/science.md)

For another domain, retain the shared pipeline and define domain-specific evidence, failure modes, and approval gates before production.

When the learning objective is an ordered procedure rather than a static fact, also read [progressive-concept-lessons.md](references/progressive-concept-lessons.md). Apply it to concept teaching and worked solutions only when construction order carries the reasoning. It supplements the domain contract; it never replaces source, learner-fit, answer, rights, or safety checks.

## Verify independently

Separate making from judging. Give the verifier the task contract, source locators, gate matrix, candidate artifact, and real comparison references, but not the implementer's confidence statement.

Treat this skill and its validators as candidates for verification too. Version the rule set, test pass/fail/blocked/regression fixtures, keep an implementer-blind holdout, measure false acceptance and false rejection, and retain a rollback point. Read [skill-quality.md](references/skill-quality.md) before publishing or materially changing the skill itself.

Record each gate as `pass`, `fail`, `blocked`, or `pending`. Route failures back to the responsible owner, make the smallest evidence-supported correction, and rerun affected regression gates.

Keep three status axes separate:

- **Work:** `pending`, `in-progress`, `complete`, or `blocked`
- **Evidence:** `draft`, `verified`, `conflict`, `stale`, `superseded`, or `excluded`
- **Release:** `locked`, `eligible`, `approved`, `published`, or `revoked`

Passing a content check does not grant publication authority. `eligible` means required gates pass; `approved` requires the named release authority; `published` additionally requires deployment or delivery read-back.

Define the result contract before judging determinacy: `single-value`, `ordered`, `set`, `range`, `rubric`, or `provisional`. A rubric-equivalent response is not a single answer, and an unknown result must not be forced into one.

Never promote an item because it looks plausible, a generator returns an answer, or an implementer says it passed.

When a source fingerprint, exact locator, answer/rubric, task contract, or verifier version changes, mark dependent evidence `stale`, lock release, and rerun only affected gates plus their regressions.

## Finish or stop honestly

Finish only when required gates pass, the integrated artifact still matches the task, affected regressions have been checked, and the final claims match recorded evidence.

If access, source evidence, authority, budget, or a required tool is missing, preserve the current state and stop as blocked. Before a token or time limit is reached, write a checkpoint containing exact workspace, branch/commit when applicable, completed gates, failed or locked items, next action, and verification commands. Do not leave an unrecorded half-change.
