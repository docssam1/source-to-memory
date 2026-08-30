# Mathematics contract

Use this contract for mathematics, quantitative reasoning, logic, geometry, and generated problem banks.

## Preserve the mathematical action

Record what the learner must actually do: calculate, draw, partition, place, fold, rotate, count hidden objects, infer a rule, explain, or prove. Do not replace a drawing task with multiple choice or a vertical calculation with unrelated prose merely because it is easier to generate.

Capture the source's given marks, diagram topology, orientation, answer form, allowed operations, distinctness conditions, units, and grade-level language.

## Learner fit

Record the target grade or age, curriculum stage, assumed prerequisite skills, expected representation, and permitted notation. Verify that instructions, number range, vocabulary, symbols, diagrams, tool use, and reasoning steps are appropriate for that learner. Difficulty may increase through constraints or representation changes, but it must not silently depend on content from a later grade.

Require a passed `learner-fit` gate with evidence for every verified learner-facing item.

## Independent answer contract

- Compute the answer independently from the generator or authored solution.
- Enumerate the full candidate space when it is reasonably bounded.
- Require exactly one intended answer when the prompt promises one.
- For open explanations, use an explicit rubric rather than pretending wording is unique.
- Reject or lock a visual when hidden parts, folds, perspective, labels, or guide lines support multiple interpretations.
- Keep the problem view free of answer fills, completion lines, or labels that reveal the result.

## Difficulty

Treat difficulty as reasoning load, not just larger numbers. Vary the number of steps, interaction of constraints, representation changes, hidden information, reversal, proof burden, and distractor similarity while preserving the type.

An easier or harder variant must remain age-appropriate and structurally related to the source. Do not let the correct choice become obvious because it is the longest, most detailed, or visually exceptional option.

## Geometry and SVG

Inspect and reuse the repository's existing Geometry model and SVG renderer before creating another renderer. Search the current worktree, Git history, sibling modules, and registered work ledger first.

Represent geometry as data: points, segments, faces, cells, folds, block coordinates, labels, constraints, and viewpoint. Derive SVG coordinates and paths from that model. Do not place decisive points or lines by eye.

Treat viewpoint, orientation, occlusion, symmetry, fold guides, cut lines, and hidden blocks as answer-bearing data. Verify both:

- **Determinacy:** the modeled constraints produce the contracted answer.
- **Observability:** the rendered prompt exposes enough information for the learner to derive it without revealing the answer.

For a visual worksheet, inspect real desktop, mobile, and A4/print renders. Do not declare completion until source structure, viewpoint, labels, answer determinacy, and all required render gates pass.

The following invocations name optional companion skills. Before invoking them, verify that each named skill is installed, inspect its local `SKILL.md`, and record its path or revision in the task ledger. If one is unavailable, do not install or download it automatically. Apply the equivalent source, determinacy, visibility, and iteration gates from this skill, or recommend a reviewed candidate through the discovery process.

A reusable Korean invocation:

```text
$source-to-memory $gfield-single-answer-visibility $iterate-until-verified를 사용해. 기존 Geometry SVG 렌더러를 먼저 조사하고 재사용해. 좌표를 눈대중으로 그리지 말고 점·선분 모델에서 계산해 SVG를 생성해. PC·모바일·A4 렌더 화면을 검사하고 원본 구조, 시선, 단일 정답이 모두 확인될 때까지 완료라고 하지 마.
```

English equivalent:

```text
Use $source-to-memory, $gfield-single-answer-visibility, and $iterate-until-verified. Inspect and reuse the existing Geometry SVG renderer first. Generate SVG from a point-and-segment model instead of eyeballing coordinates. Inspect desktop, mobile, and A4 renders, and do not declare completion until the source structure, viewpoint, and answer determinacy are all verified.
```

## Release gates

- source form and answer semantics match
- independent result or exhaustive uniqueness check passes
- the required `learner-fit` gate passes for the stated grade, age, curriculum stage, and prerequisites
- units, notation, and diagram labels are correct
- distractors are wrong for a specific reason and remain distinguishable
- text and visuals fit the target age
- desktop/mobile/print rendering is readable when applicable
- approved answer contains exactly the intended response and explanation
