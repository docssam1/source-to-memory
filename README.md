[English](README.md) | [한국어](README.ko.md)

# Evidence Circuit Skills

<p align="center">
  <img src="assets/evidence-gated-learning-pipeline-hero.png" alt="Private sources become evidence-routed and independently verified learning outputs" width="100%">
</p>

> **Do not merely teach an agent to generate. Make expert judgment explicit, testable, reversible, and releasable.**

This is not another prompt pack or OCR archive. It turns tacit educational judgment into source locators, domain contracts, validator evidence, independent gates, regression checks, and executable handovers.

## Overview

This repository contains a small, related skill pack:

- `source-to-memory` builds an OCR-free evidence catalog containing source identities, fingerprints, concise metadata, and exact locators.
- `evidence-gated-learning-pipeline` turns source-grounded educational work into explicit task, evidence, verification, approval, and release gates.

Neither skill turns private books, answer keys, student data, or source collections into a public content archive. OCR may help locate evidence, but it is never proof.

| Content extraction memory | Source to Memory |
| --- | --- |
| Copies or OCRs source text | Stores source identity and routing metadata |
| Searches extracted prose | Searches compact titles, aliases, and tags |
| Can lose page layout and figures | Points to a page, slide, timestamp, cell, or code symbol |
| Can become stale silently | Compares SHA-256 source fingerprints |
| Mixes notes and facts | Tracks verification and release states explicitly |

## Included skills

| Skill | Use it for | Main resources |
| --- | --- | --- |
| `source-to-memory` | Large private source collections, exact evidence retrieval, stale-source detection, audits, and handovers | Catalog schema, routing policy, `source_memory.py` |
| `evidence-gated-learning-pipeline` | Source-faithful worksheets, assessments, lessons, learning apps, answer audits, and other accuracy-sensitive deliverables | Pipeline ledger, math, English, science, and handover contracts, `pipeline_gate.py` |

Both skill folders follow the Agent Skills convention: a required `SKILL.md`, optional `agents/openai.yaml`, and task-specific `references/` or `scripts/`.

## How the skills work together

```text
request and task contract
        |
        v
source-to-memory catalog: source ID + fingerprint + exact locator
        |
        v
smallest sufficient original evidence
        |
        v
evidence-gated pipeline: build + independent checks + approval + release read-back
```

Use `source-to-memory` when evidence must survive across tasks or sessions. The learning pipeline can reuse those record IDs in its ledger. If no catalog exists, the pipeline can use a short evidence map instead; absence from an index never proves that a source does not exist.

Keep work, evidence, and release status separate. A completed implementation is not automatically verified, and verified content is not automatically approved for publication.

![Evidence Circuit roadmap](assets/evidence-circuit-roadmap.svg)

## Reuse before invention

Before planning new work, the pipeline checks the current repository, worktree, Git history, ledgers, handovers, source memory, and installed skills for the same capability. A matching verified work key is reused; in-progress work is continued; stale work reruns only affected gates.

Only a real capability gap triggers external discovery. Candidate skills are compared by fit, overlap, license, permissions, dependencies, maintenance, security, and tests. The pipeline recommends first and never installs or copies a third-party skill without user authorization and license compliance.

## Installation

The installers validate each source `SKILL.md`, exclude caches and local-data artifacts, stage the new copy beside its destination, replace an existing destination through a backup, roll back a failed replacement, reject symlink or reparse-point destinations, and verify the installed `SKILL.md`.

### Targets

| Target | Directory | Notes |
| --- | --- | --- |
| `Common` / `common` | `$HOME/.agents/skills` | Default. Used by Codex and common Agent Skills clients. |
| `Claude` / `claude` | `$HOME/.claude/skills` | Explicit opt-in for Claude Code. May be combined with the common target. |
| `CodexHome` / `codex-home` | `$CODEX_HOME/skills` | Optional compatibility target. Use instead of common, never together with it. |

The default installs both skills to the common target. Select `source-to-memory`, `evidence-gated-learning-pipeline`, or `all`. The installers never remove legacy copies in other roots; inspect and migrate those separately.

### Windows PowerShell

```powershell
# Validate both skills and show the default common-target plan.
.\install-global.ps1 -DryRun

# Install both skills to $HOME\.agents\skills.
.\install-global.ps1

# Install only the learning pipeline for common agents and Claude Code.
.\install-global.ps1 -Skill evidence-gated-learning-pipeline -Target Common,Claude

# Use CODEX_HOME instead of Common, plus an explicit Claude copy.
.\install-global.ps1 -Skill all -Target CodexHome,Claude
```

### macOS and Linux

```bash
# Validate both skills and show the default common-target plan.
sh ./install-global.sh --dry-run

# Install both skills to $HOME/.agents/skills.
sh ./install-global.sh

# Install only the learning pipeline for common agents and Claude Code.
sh ./install-global.sh \
  --skill evidence-gated-learning-pipeline \
  --target common --target claude

# Use CODEX_HOME instead of common, plus an explicit Claude copy.
CODEX_HOME="$HOME/.codex" sh ./install-global.sh \
  --skill all --target codex-home --target claude
```

### Installer safety

- `--dry-run` or `-DryRun` performs source and destination preflight without writing.
- Common and `CODEX_HOME` are mutually exclusive to avoid duplicate Codex discovery copies.
- Existing destination files are replaced as a complete skill directory, so removed source files do not remain stale.
- `__pycache__`, bytecode, test caches, temporary files, logs, `.env*`, and local catalog or ledger data are not installed.
- A destination path or tree containing a symlink or Windows reparse point is rejected rather than followed.
- Replacement is transactional per destination. A failed verification restores the previous directory when one existed.

## Quick start

Run these examples from the repository root. Keep each project's catalog and ledger separate.

### Source memory

**macOS and Linux**

```bash
python3 skill/source-to-memory/scripts/source_memory.py init \
  .source-memory/source-memory.json \
  --name "My verified sources" --root "/private/sources"

python3 skill/source-to-memory/scripts/source_memory.py add-source \
  .source-memory/source-memory.json "/private/sources/manual.pdf" \
  --id manual-v1 --title "Manual v1" --kind pdf --sensitivity private

python3 skill/source-to-memory/scripts/source_memory.py query \
  .source-memory/source-memory.json "approval flow"
```

**Windows PowerShell**

```powershell
py -3 skill/source-to-memory/scripts/source_memory.py init `
  .source-memory/source-memory.json `
  --name "My verified sources" --root "D:/private/sources"

py -3 skill/source-to-memory/scripts/source_memory.py check `
  .source-memory/source-memory.json
```

The source-memory commands are `init`, `locate`, `add-source`, `add-record`, `check`, `refresh`, `query`, and `bundle`. Query metadata before opening originals. Bundles use only `verified` records unless `--include-nonverified` is explicitly requested for an audit. Use `refresh --write` only after reviewing a changed fingerprint and its dependent evidence.

### Pipeline ledger

**macOS and Linux**

```bash
python3 skill/evidence-gated-learning-pipeline/scripts/pipeline_gate.py init \
  .evidence-pipeline/pipeline.json \
  --id science-unit --title "Science unit" --domain science \
  --objective "Verify claims, diagrams, and release evidence" \
  --learner-stage "Grade 5, 2022 curriculum" \
  --release-authority "science-lead"

python3 skill/evidence-gated-learning-pipeline/scripts/pipeline_gate.py check \
  .evidence-pipeline/pipeline.json
python3 skill/evidence-gated-learning-pipeline/scripts/pipeline_gate.py summary \
  .evidence-pipeline/pipeline.json
```

**Windows PowerShell**

```powershell
py -3 skill/evidence-gated-learning-pipeline/scripts/pipeline_gate.py init `
  .evidence-pipeline/pipeline.json `
  --id math-unit --title "Math unit" --domain math `
  --objective "Verify source shape, answer, rendering, and release evidence" `
  --learner-stage "Grade 3, 2022 curriculum" `
  --release-authority "curriculum-lead"

py -3 skill/evidence-gated-learning-pipeline/scripts/pipeline_gate.py check `
  .evidence-pipeline/pipeline.json
```

## Domain invocation

Invoke `evidence-gated-learning-pipeline` explicitly when the task needs a visible source, answer, rendering, or release contract. The skill reads only the relevant domain reference.

### Mathematics

The mathematics contract preserves the learner's actual action, independently computes or enumerates answers, checks uniqueness when a single answer is promised, and verifies age-appropriate difficulty and rendered output.

### Geometry invocation

Geometry and SVG work additionally checks the repository's geometry model, viewpoint, occlusion, orientation, fold axes, guide marks, determinacy, observability, and real desktop/mobile/A4 rendering.

The named companion skills in the prompt below are optional. Verify their installed local copies before invoking them; this repository does not auto-install or redistribute those companions.

```text
Use $source-to-memory, $gfield-single-answer-visibility, and $iterate-until-verified.
Inspect and reuse the existing Geometry SVG renderer first. Generate SVG from a
point-and-segment model instead of eyeballing coordinates. Inspect desktop,
mobile, and A4 renders, and do not declare completion until the source structure,
viewpoint, and answer determinacy are all verified.
```

### English

The English contract records passage rights and `authoring_mode`, separates passage and question difficulty, checks grade and proficiency fit, requires exact answer evidence, audits distractors, and uses observable rubrics for open writing. An unavailable protected original locks only reconstruction or unsupported source-fidelity claims; it does not block lawful `newly-authored` passages. New writing can pass or fail on its own learner-fit and answer evidence. `source-faithful` and `licensed-adaptation` items require current verified source records.

### Science

The science contract separates observation, data, model, inference, and claim; uses current authoritative evidence where needed; checks units and uncertainty; and validates experiment safety, diagrams, and claim-evidence-reasoning rubrics.

### Progressive concept and worked-solution lessons

When construction order is the learning content, the pipeline applies an additional [progressive concept lesson contract](skill/evidence-gated-learning-pipeline/references/progressive-concept-lessons.md). It derives scenes from validated semantic data, introduces one focal change per beat, computes geometry from a model, and verifies attention, controls, promised render surfaces, answer determinacy, and negative controls for automated checks. Instructional and answer-key print projections preserve a self-contained final still; learner assessment pages remain answer-free. Static facts do not need this mode, and language lessons may treat audio or timing as content when the English contract requires it.

## Privacy and publication

`check --public` is a heuristic lint, not a privacy certification or publication authorization. It can catch known forbidden fields, path patterns, and some credential-shaped data, but it cannot determine copyright, consent, source rights, every identifier, or whether a title, alias, note, locator, or summary is safe to disclose.

Human review is required before publishing any catalog, ledger, bundle, report, or generated artifact. Review both current files and Git history. Never publish copyrighted source pages, private transcripts, answer keys, student data, credentials, private absolute paths, or sensitive originals. Keep authorization at the original storage layer; catalogs and ledgers are not access-control systems.

Treat `query`, `bundle`, and `summary` output as private unless reviewed. A successful public scan does not grant release authority. The named human or organizational release authority must still approve publication.

## The skill can be wrong

The pipeline is a fallible operating policy, not an authority. A rule may be outdated, over-block valid work, miss an error, or encode one project's assumptions as universal truth.

Every material skill revision therefore needs versioned gate and validator contracts, positive and negative fixtures, ambiguous cases that must remain blocked, regression cases, an implementer-blind holdout, independent review, cross-platform installation checks, and a rollback point. A green test suite proves only the tested contracts; it does not prove every source, answer, or release is correct.

The current bounded qualification record is [audits/2026-08-30-independent-review.md](audits/2026-08-30-independent-review.md). Its reusable math, English, and science policy cases live in [tests/fixtures/domain-holdout.json](tests/fixtures/domain-holdout.json); executable validator regressions live in [tests/test_pipeline_gate.py](tests/test_pipeline_gate.py).

## Repository layout

```text
skill/
  source-to-memory/
    SKILL.md
    agents/openai.yaml
    references/
    scripts/source_memory.py
  evidence-gated-learning-pipeline/
    SKILL.md
    agents/openai.yaml
    references/
      math.md
      english.md
      science.md
      progressive-concept-lessons.md
      pipeline-ledger.md
      memory-and-handover.md
      discovery-and-dedup.md
      model-routing.md
      skill-quality.md
    scripts/pipeline_gate.py
assets/
  evidence-gated-learning-pipeline-hero.png
  evidence-circuit-roadmap.svg
tests/
install-global.ps1
install-global.sh
```

Keep project-specific knowledge in `.source-memory/source-memory.json` and process state in `.evidence-pipeline/pipeline.json`. Do not modify the reusable skill to store one project's conclusions.

## Validation

```bash
python3 -B -m unittest discover -s tests -v
sh -n install-global.sh
sh ./install-global.sh --dry-run
```

```powershell
py -3 -B -m unittest discover -s tests -v
.\install-global.ps1 -DryRun
```

Before release, validate both skill folders, test installer updates in isolated home directories on Windows, macOS, and Linux, confirm excluded local data was not copied, and verify discovery in each intended agent.

## License

MIT. Source documents, catalogs, ledgers, and generated learning content retain their own access, copyright, consent, and publication restrictions.
