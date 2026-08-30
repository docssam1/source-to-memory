# Progressive concept lessons

Use this contract when the learner must understand an ordered procedure: grouping quantities, decomposing a value, transforming a diagram, constructing a proof, tracing a process, or following an experiment. Do not force this format onto a static definition or fact.

This is a cross-domain release contract distilled from the `concept-whiteboard-lesson` skill. It keeps the transferable teaching and verification rules while leaving project-specific generators, renderer names, languages, and UI choices in their owning repository.

## Preserve the learning action

Define what the learner should do next at each stage. A completed diagram with changing highlights is not equivalent to teaching how that diagram is constructed.

- Start from the smallest meaningful state and introduce the reasoning in order.
- Add one new focal change per beat. Causally inseparable marks may be grouped as one semantic action, but record why splitting them would misrepresent the procedure.
- Clear or soften the previous emphasis before the next focal action begins.
- Preserve the supplied problem, values, labels, answer contract, and source relationship unless the task explicitly authorizes revision.
- A worked solution uses the same strategy on the current problem data. Do not hand-author a second, drifting explanation when validated generator steps already exist.

For assessment surfaces, the task contract must say when a hint or worked solution becomes available. Do not reveal answer-bearing steps before an authentic attempt unless the learning design explicitly calls for guided practice. Mark whether the item expects a learner response and whether it displays worked answer steps; either condition can require an answer contract.

## Build scenes from semantic data

Derive the scene from validated problem or lesson data, not from display prose.

- Reuse semantic generator fields or add an additive `scene` model that exposes values already computed by the generator.
- Do not recover operands or geometry by parsing TeX, HTML, captions, or screenshots when structured data can expose them directly.
- Give scene objects stable semantic IDs and keep an ordered beat list with explicit targets and actions.
- Compute coordinates from a point, segment, grid, graph, or domain model. Reuse the project's renderer before introducing another one.
- Record the generator or source locator and a reproducible seed in the private evidence ledger when the content is generated. A shipped scene or public manifest receives only reviewed public-safe aliases and values; never serialize private paths, protected source identifiers, or reproducing seeds by default.
- Check an independently stated domain invariant: conserved quantity, equivalent value, valid transformation, causal order, or another relationship appropriate to the subject. Exercise it across many seeds only for generated content.

## Design every output surface

Declare both the surface and its role before verification: interactive lesson, learner assessment, instructional print, or answer key. A screen animation, a learner problem page, and a printed explanation are different projections of the same lesson.

- Interactive output needs usable play, pause, restart, step, speed, keyboard, touch, and reduced-motion behavior when those controls are part of the product.
- Replay begins at the first visual state.
- Timing and color cannot be the only carriers of meaning.
- Instructional and answer-key print projections need a final still that explains the procedure without animation or audio.
- Learner-facing assessment pages stay answer-free unless the task explicitly authorizes guided practice. Keep worked steps and answer-bearing final stills in a separate instructional or answer-key projection.
- Verify real desktop, narrow mobile, and paged output when the task promises those surfaces; a print-styled screenshot is not a paged-output check.

## Keep language and audio subordinate to the learning target

Use the displayed explanation as the stable semantic script where the subject is not spoken language. Author each shipped locale naturally, and check that captions, print text, and speech express the same step. Key cached audio by the exact spoken text so revised wording cannot silently play an old recording.

Do not universalize the math rule that audio is optional. In pronunciation, listening, prosody, or other language-learning tasks, sound and timing may be part of the learning target. The relevant domain contract decides whether audio is optional, required, or itself assessed.

## Required evidence for this mode

Select stable gate IDs that match the artifact, and make each required gate carry a concrete evidence locator:

- `instructional-sequence`: the ordered beats teach the contracted procedure, one focal change at a time.
- `representation-fidelity`: every displayed value and relationship comes from the validated lesson data and satisfies the domain invariant.
- `attention`: a human reviewed each beat and found one clear place to look.
- `render-surfaces`: every promised screen or paged surface was rendered and inspected.
- `playback-controls`: required controls, replay, input methods, and reduced motion were exercised.
- `final-still`: instructional or answer-key paged output stands alone without motion or sound.
- `answer-visibility`: learner assessment pages and interactive assessments contain no unapproved worked steps or answer-bearing final state before the contracted unlock point.
- `language-audio-alignment`: required locales and audio agree with the displayed step.
- `answer-contract`: every prompt, blank, or choice has the declared result contract and is independently verified.
- `negative-control`: when automated checks exist, each was deliberately made to fail, observed failing, and restored. Do not fabricate this gate for a wholly human-reviewed artifact.

The existing `learner-fit`, source, rights, privacy, safety, and release gates still apply. Omit only gates that are genuinely outside the declared surfaces or task, and record that scope in the task contract rather than marking an unrun required gate as passed.

## Verification report

Record the following without relying on a generic "looks good" statement:

- what became newly visible or changed in each beat
- the human attention judgment for each beat
- invariant checked, plus seed count for generated scenes
- actual desktop, mobile, and paged artifacts inspected
- exhaustive bounded answer-space verification where feasible, or independent rubric verification where enumeration does not apply
- the defect introduced for each negative control and the check that caught it

Stop as `blocked` when decisive source data, a required representation, learner-level evidence, answer evidence, or a promised render surface cannot be inspected. A plausible animation is not release evidence.

## Reference lineage

The transferable rules above were reviewed against [`docssam1/lete-on`'s `concept-whiteboard-lesson`](https://github.com/docssam1/lete-on/tree/b702dcb6a8a89ef4b1c25dfd098ede690fa0b668/skills/concept-whiteboard-lesson). The authorization and reuse boundary are recorded in [the integration audit](../../../audits/2026-08-30-concept-whiteboard-integration.md). Recheck later revisions before importing additional project-specific behavior.
