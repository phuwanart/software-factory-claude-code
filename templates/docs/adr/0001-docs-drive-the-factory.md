# ADR-0001: Docs drive the factory

- Date: <fill: YYYY-MM-DD>
- Status: accepted

## Context

The software factory builds GitHub issues into pull requests. Without a written plan, each job decides what the product should do from the issue alone. The docs-first workflow (requirements, design, milestones and tasks in `docs/`, one task at a time) keeps those decisions with a human.

## Decision

- `docs/` is the source of truth. Milestones are planned with a human: requirements, design and a task file. Each task becomes one GitHub issue labelled `factory`, titled with its task id (`factory/bin/issues M<n>` opens them); the factory builds it as one PR.
- Intake accepts an issue with no task id only when it is a bug or a small change that needs no requirement or design change; a new feature gets NEEDS-INFO asking for it to be planned first.
- Requirements, design, ADRs and task files are planning docs: listed in `factory/config.json` `protected_paths`, so a job cannot change them. A job that needs one changed stops with `STATUS: BLOCKED` and goes to a human.
- The builder ticks its own task in `docs/progress.md` inside the PR.
- Issue numbers are not written back into the docs: the task id in the issue title is the link.
<!-- git flow -->
- Full git flow: the factory's base branch is `develop` (also GitHub's default branch, so a merged PR closes its issue); `main` holds tagged releases only. The factory may merge its approved PRs into `develop` without asking.
<!-- /git flow -->
<!-- trunk -->
- The factory's base branch is `<fill: base branch>`, the default branch. The factory may merge its approved PRs into it without asking.
<!-- /trunk -->
- Tests: every requirement and acceptance criterion gets an automated test; browser-only criteria are checked by hand and written down.

## Consequences

- `/factory run` must run from a checkout of the base branch, since the factory reads its agents, config and checks from the main checkout.
- `factory/bin/issues` refuses a milestone whose task file isn't on the base branch yet, so the plan merges before its issues exist.
- Editing design needs a planning session, which is slower than letting a job change it but keeps the design reviewed by a human.
