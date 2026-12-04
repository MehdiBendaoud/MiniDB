---
name: project-coherence
description: Review the relevant impact surface before changing a project, preserve related contracts, and validate cross-component behavior without exploring unrelated code.
---

# Project Coherence

Use this skill before implementing a feature, bug fix, refactor, or configuration
change in an existing project. The goal is to catch side effects and keep
related parts consistent without turning every task into a full-repository
audit.

## Workflow

1. **Define the requested behavior.** Write down the observable outcome,
   boundaries, and existing behavior that must remain. Keep assumptions
   explicit; ask only when an unresolved choice changes an important contract,
   data behavior, or user-facing workflow.
2. **Map the smallest relevant path.** Find the entry point, implementation,
   and direct callers or consumers. Search for established helpers and similar
   behavior before adding new logic. Prefer semantic references or call
   hierarchy; otherwise use narrow file globs and targeted text searches.
3. **Check adjacent contracts where the change can reach them.** Consider:
   - public function or command syntax, callers, and return values;
   - data shape, types, nulls, indexing, units, and validation;
   - errors and how the shell, UI, or API reports them;
   - persistence, serialization, migrations, and backward compatibility;
   - help text, examples, README, and directly related learning material;
   - tests for the changed behavior and its important neighboring behavior.
4. **Expand only when evidence requires it.** Follow newly discovered callers,
   shared state, or failing tests. Read broader architecture or the whole
   project only when the change is cross-cutting, the user requests a review,
   or a narrower trace cannot establish the relevant contracts. Stop exploring
   when the producer, consumers, and validation surface are understood.
5. **Implement the smallest coherent change.** Update the source of the
   behavior and keep dependent call sites, validation, help, documentation, and
   tests aligned. Preserve existing interfaces unless the request requires a
   deliberate change. Avoid unrelated cleanup, duplicated logic, silent
   fallbacks, and speculative abstractions.
6. **Validate the actual contract.** Add a few focused tests that fail without
   the change, including a regression or edge case when relevant. Run the
   narrowest useful tests first; run the broader suite when shared behavior or
   integration paths changed. Inspect the final diff and worktree for unrelated
   edits or accidental data/configuration changes.

## Efficiency Rules

- Inspect in batches: identify likely files, then read independent files or
  ranges together.
- Prefer references and narrow searches over opening every file. Avoid repeating
  searches or rereading unchanged context.
- Keep an impact map concise: **behavior → producer → consumers → contracts →
  tests/docs**.
- Do not infer a side effect from names alone; verify actual call sites and data
  flow.
- If an unrelated pre-existing issue appears, leave it untouched unless it
  blocks the requested change or is made worse by it.

## Completion

Report the behavior changed, important compatibility or side-effect decisions,
the files or areas updated, and the exact validation run. Call out remaining
assumptions or untested paths rather than implying they were verified.
