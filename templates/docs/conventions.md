# Conventions

Read it when you write code, tests or a commit.

## Code

- Lint is <fill: the linter, its config and its command>. Match the surrounding code; keep comment density like its neighbours.
- Each calculation is defined in one place. Records people enter are the source of truth: anything derived from them and stored must be rebuildable from them, and missing data is never invented to fill a gap.
- Style and markup rules are in `ui.md`; layers and entry points in `architecture.md`.

## Tests

- Every requirement and acceptance criterion a task or spec lists gets an automated test in <fill: the test framework>. A criterion only a browser can show (layout at 375px, focus rings, no reload) is checked by hand, and the check is written down with what was seen: in `build.md` for a factory job, in the Done report otherwise.
- A fixed bug gets a test that fails without the fix, committed before the fix.
- A new test must fail with the code it covers taken out.
- Never weaken or edit an assertion to make a test pass; fix the code.

## Git flow

Branches:
- `<fill: production branch>`: production only. From the first release on, every merge into it is a tagged release (`vX.Y.Z`, matching `VERSION`).
- `develop`: integration branch, GitHub's default branch, and the base for new work.
- `feature/<slug>`: hand-built work, from `develop`, back to `develop`.
- `factory/<job-id>`: a factory job's branch, from `develop`, merged back by the factory (see CLAUDE.md).
- `release/<x.y.z>`: from `develop`; only the version bump, `CHANGELOG.md` and bug fixes. Merges to `<fill: production branch>` (tag `vX.Y.Z`) and back to `develop`.
- `hotfix/<x.y.z>`: from `<fill: production branch>`; merges to it (tag) and to `develop`. An open release picks the fix up with `factory/bin/release ready`.

Rules:
- Commit only on a `feature/`, `factory/`, `release/` or `hotfix/` branch. Found yourself on `<fill: production branch>` or `develop`? Create the right branch first.
- Before branching: `git fetch` and start from the up-to-date base (`origin/develop`, or `origin/<fill: production branch>` for a hotfix).
- Merge with `--no-ff` (a GitHub merge commit counts) so every branch stays visible in history.
- One branch = one concern. Unrelated fixes found in passing are noted, not fixed there.
- Commit in small steps. Messages are one short sentence starting with a verb, in the style of `git log --oneline`.
- `factory/checks.sh` passes before any merge. Red means stop and report, never merge.
- Work reaches `develop` only through a pull request, merged on GitHub by a human or by the factory's own scripts. Only a human merges into `<fill: production branch>`. `factory/bin/guard` stops an agent that tries another way. `factory/bin/release` makes the release branches, tags and changelog; never do those by hand.
- Ask before: pushing, deleting a branch, or any force push or rebase of a shared branch. A `/factory run` is that permission for its own job branches, PRs and merges into `develop`; a `/factory release` or `hotfix` for its own branch, tag and merge back into `develop`; nothing more.
- After a hand merge: delete the local branch and report what was merged where.
