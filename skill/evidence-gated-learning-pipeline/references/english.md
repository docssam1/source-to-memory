# English and language contract

Use this contract for reading, vocabulary, grammar, listening, writing, and language assessment.

## Source and rights

- Identify whether the passage is supplied, licensed, public domain, or newly authored.
- Do not reconstruct or invent missing source text from a translation, answer key, filename, or partial OCR.
- Store source identity and exact locator rather than copyrighted full text in public memory or ledgers.
- Keep passage difficulty and question difficulty as separate dimensions.

Do not block lawful new passage creation merely because a protected original is unavailable. Lock only the branch that would reconstruct the missing source or claim source fidelity without evidence.

When the requested outcome permits original practice content, proceed through a clean-room authoring path: choose facts, examples, characters, organization, and wording independently; preserve only abstract learning objectives or assessment mechanics; verify the new passage and questions on their own evidence; and label the result `newly-authored`. Do not call it a restoration, transcription, adaptation, or faithful variant of an inaccessible source.

Record the authoring mode as one of:

- `source-faithful`: the supplied or authorized source and its exact locator support the result
- `newly-authored`: expression and passage structure were created independently for the stated learning objective
- `licensed-adaptation`: the applicable permission and transformation boundary are recorded

An unavailable source blocks only `source-faithful` work. It does not block `newly-authored` work.

For an English or language pipeline item, store the selected value in `authoring_mode`. The validator permits `newly-authored` work without original-source records. It requires current verified `source_records` for `source-faithful` and `licensed-adaptation` work; permission evidence remains a separate required rights gate.

## Learner fit

Record the intended school grade or age, curriculum stage, and language proficiency before authoring or judging the material. Check sentence length, vocabulary load, syntax, passage length, background knowledge, cultural assumptions, required inference, response mode, and expected reading speed against that learner profile. A short passage can still be conceptually difficult; a long passage can be linguistically simple.

Calibrate passage difficulty and question difficulty separately. A grade-appropriate passage must not be paired with questions that silently require substantially later grammar, vocabulary, background knowledge, or reasoning. Conversely, an advanced passage does not become grade-appropriate merely because the question is easy.

For generated stories and options, keep names, situations, and instructions natural for the learner. Avoid distractors that require obscure vocabulary unrelated to the skill being tested.

## Answer and distractor contract

- Every objective answer must be supported by an exact passage, audio, rule, or rubric locator.
- Verify that no other option becomes defensible under a reasonable reading.
- Keep option length, grammatical shape, detail, and tone balanced so the longest or most polished option does not reveal the answer.
- Test distractors against common, identifiable misconceptions.
- For writing, use a rubric with observable criteria and do not claim one unique wording.
- For listening, verify audio/text alignment, timing, speaker clarity, and playback behavior.

## Release gates

- a required `rights` gate records source permission, adaptation permission, or clean-room authorship and passes with audit, decision, or source evidence
- the authoring mode is explicit, and unavailable-source reconstruction is not disguised as new writing
- the required `learner-fit` gate repeats the exact target grade, age or proficiency and records language, representation, prerequisite, reasoning-load, and response-mode review evidence
- language, topic, reasoning load, response mode, and background knowledge fit the learner
- answer evidence is exact and current
- distractors are plausible but unambiguously wrong
- instructions and examples do not leak the answer
- typography, audio, mobile, and print behavior are verified when applicable
- explanations cite the relevant language evidence rather than merely restating the answer
