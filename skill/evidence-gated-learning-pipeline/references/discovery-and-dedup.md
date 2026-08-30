# Discovery and duplicate-work control

Run this preflight before planning a new implementation.

## Inspect local truth first

1. Read repository instructions and storage notices.
2. Check the current worktree, branch, uncommitted files, ignored files, and remote relationship without resetting or cleaning.
3. Search source, tests, documentation, issue or task ledgers, handovers, installed skills, and Git history for the requested capability and its aliases.
4. Query the nearest source-memory and pipeline ledgers.
5. Reuse an existing model, renderer, parser, generator, validator, or component when its contract matches.

Record a stable work key from the normalized task contract (domain, objective, learner stage, release authority, authoring mode where applicable, exclusions, authorized actions, approval boundary, and definition of done), case-preserved repository identity, source fingerprints and locators, affected module, and gate-set version. Do not case-fold repository names, paths, or source identities that may be case-sensitive.

If a matching item is complete and its evidence is current, verify and reuse it. If it is in progress, continue from its checkpoint. If it is stale, rerun only affected gates. Do not create a parallel implementation merely because it is easier to find.

## Discover skills only for a real capability gap

Inventory installed and repository-local skills before searching online. If no suitable skill exists, search authoritative registries, official documentation, and well-maintained public repositories for candidates.

Validate folder and frontmatter compatibility against the [Agent Skills specification](https://agentskills.io/specification). Treat a public GitHub repository as viewable, not automatically reusable; confirm an explicit license and its terms using the repository's license file and [GitHub's licensing guidance](https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/customizing-your-repository/licensing-a-repository).

Assess each candidate before recommending it:

- task and tool fit
- explicit license and redistribution terms
- source ownership and maintenance activity
- minimal permissions and dependency surface
- readable scripts with no credential harvesting, destructive defaults, or hidden network upload
- compatibility with the Agent Skills directory and frontmatter specification
- overlap with installed skills
- evidence that examples and tests match current behavior

Present a short comparison: candidate, useful capability, overlap, risks, license, and recommendation. Recommend first. Do not install, execute, copy, or publish a third-party skill without user authorization and applicable license compliance.

If no safe candidate is better than the current workflow, say so and extend the local skill with the smallest missing contract.

## Keep the decision auditable

Store only references and decisions, not copied source content:

- search date and query
- candidate URL and immutable revision when available
- license identifier
- accepted, rejected, or deferred
- reason and reviewer
- resulting local skill or task ID

Online discovery can miss private branches, unpublished work, or recently changed projects. It never replaces local repository and worktree inspection.
