# Install the software factory

You are a coding agent installing this factory into the user's project, whatever
its stack. Copy what's generic, adapt what's repo-specific, verify it, and
report. Work in the project's root, with Claude Code started there.

If the project already has `factory/bin/job`, it has an earlier edition: follow
[Upgrade](#upgrade) at the end instead.

The source is the folder or repository the user pointed you at. Call it `SRC`.
For a GitHub repository, clone it into a temporary directory outside the project
and use that path.

## 0. Check the project

Stop and tell the user if any of these fail:

- It's a git repo with an `origin` on GitHub, `gh auth status` shows a user who
  can push to it and manage its labels, and the working tree is clean.
- `claude --version` is 2.1.257 or later (the intake agent runs on Fable) and
  `python3 --version` is 3.10 or later. The scripts use only the standard
  library.
- The project's own tests pass on its default branch. Find the command in its CI
  workflows, `CLAUDE.md`, `AGENTS.md`, `README` or manifest. A project with no
  tests can still use the factory, but its gate proves little: say so and ask
  whether to go on.
- None of the files in step 2 already exist. If one does, show the clash and ask
  before overwriting. An existing `docs/` folder is fine: the templates go in
  beside what's there, and for each taken name ask whether to merge or replace.

Warn, but go on, if `agent-browser --version` fails on a project with web pages:
the builder and the UX and UI reviewers then check pages with `curl` and can't
take screenshots.

Then ask the user, in one question dialog:

- **What is the app for?** One sentence on what it does and who uses it.
- **Which branch is production?** Offer the default branch first. It will hold
  only releases, and the factory works on `develop`.
- **May I set up GitHub?** Push `develop`, make it the default branch (so a
  merged pull request closes its issue), and create the three factory labels.
  Without this the factory can't run.
- **Protect the production branch?** A ruleset that requires a pull request and
  blocks force pushes and deletion. `factory/bin/guard` only stops agents, and
  can be bypassed; this is what really enforces the rule. Private repositories
  need a paid GitHub plan for it.

## 1. Set up git flow

`<production>` is the branch the user chose.

1. `git fetch origin`. If `origin/develop` exists, check that
   `git merge-base --is-ancestor origin/<production> origin/develop` succeeds. If
   it fails, `<production>` has commits `develop` lacks: show them and ask before
   going on. If there is no `develop`, create it on GitHub from production:
   `git push origin origin/<production>:refs/heads/develop`. If the production
   branch doesn't hold what is in production, tell the user now.
2. `git fetch origin`, then
   `git switch --no-track -c feature/install-factory origin/develop`. Everything below happens there and
   reaches `develop` through a pull request.
3. `gh repo edit --default-branch develop`.
4. The labels:

   ```bash
   gh label create factory --color 5319E7 --description "Build this with the software factory"
   gh label create factory:needs-info --color FBCA04 --description "The factory asked the author a question"
   gh label create factory:needs-human --color D93F0B --description "The factory needs a human decision on the PR"
   ```

Do these before step 2: once `.claude/settings.json` is in place, the guard hook
stops you from pushing to `develop`.

## 2. Copy

Copy these files to the same paths in the project, unchanged:

```
.claude/settings.json
.claude/skills/factory/SKILL.md
.claude/skills/factory/milestones.md
.claude/skills/factory/release.md
.claude/agents/intake.md
.claude/agents/spec-writer.md
.claude/agents/builder.md
.claude/agents/reviewer-code.md
.claude/agents/reviewer-security.md
.claude/agents/reviewer-ux.md
.claude/agents/reviewer-ui.md
.claude/agents/approver.md
factory/config.json
factory/checks.sh
factory/bin/job
factory/bin/gate
factory/bin/route
factory/bin/issues
factory/bin/guard
factory/bin/release
factory/dashboard.html
factory/NOTICE.md
```

Copy these to `docs/` (`templates/docs/requirement.md` becomes
`docs/requirement.md`, and so on):

```
templates/docs/requirement.md
templates/docs/decision.md
templates/docs/tech-stack.md
templates/docs/architecture.md
templates/docs/conventions.md
templates/docs/ui.md
templates/docs/milestones.md
templates/docs/progress.md
templates/docs/learnings.md
templates/docs/cost.md
templates/docs/design/README.md
templates/docs/intent/_template.md
templates/docs/tasks/_template.md
templates/docs/adr/0000-template.md
templates/docs/adr/0001-docs-drive-the-factory.md
templates/docs/archive/.gitkeep
templates/docs/sessions/.gitkeep
```

```bash
for f in <the first list>; do mkdir -p "$(dirname "$f")" && cp "$SRC/$f" "$f"; done
for t in <the second list>; do
  f="docs/${t#templates/docs/}"; mkdir -p "$(dirname "$f")" && cp "$SRC/$t" "$f"
done
cp "$SRC/LICENSE" factory/LICENSE
chmod +x factory/checks.sh factory/bin/*
```

If the project already has `.claude/settings.json`, merge the `permissions.deny`
entries and the `PreToolUse` hook into it instead of overwriting it. Don't copy
`README.md`, `DESIGN.md`, `INSTALL.md`, `docs/` or `test/`: they describe the
reference, not the user's project. The license goes to `factory/LICENSE`, so it
covers the factory and isn't mistaken for the project's own.

## 3. Adapt

Replace every `<fill: ...>` in the files you copied with what it asks for. Other
`<...>`, such as `<job-id>` or `M<n>`, are part of the rules and stay.

**`factory/checks.sh`.** Replace the placeholder with what the project's CI runs
on a pull request, in this order: install dependencies from the lockfile, lint,
typecheck, tests, build. For example:

| Stack | Typical commands |
|---|---|
| Node | `npm ci --prefer-offline`, `npm run lint`, `npm run typecheck`, `npm test`, `npm run build` |
| Python | `uv sync --frozen`, `uv run ruff check`, `uv run mypy .`, `uv run pytest -q` |
| Go | `go vet ./...`, `go test ./...`, `go build ./...` |
| Rust | `cargo fmt --check`, `cargo clippy -- -D warnings`, `cargo test` |
| Ruby on Rails | `bundle install --quiet`, `bin/rubocop`, `bin/brakeman`, `RAILS_ENV=test bin/rails db:prepare`, `bin/rails test` |

These are shapes, not answers: use the project's own commands and package
manager. The script runs with a job's worktree as its working directory. It must
be non-interactive, exit non-zero on any failure, and leave no tracked file
changed (no `--fix`, no snapshot updates). Leave out audits against an advisory
feed: one new CVE would fail every job at once, whatever its branch does. Keep
`set -euo pipefail`.

**Worktrees.** Each job runs in its own fresh checkout under `.worktrees/`, up to
`concurrency` at a time. It has none of the gitignored files. Settle these, and
say in your report what you chose:

- **Database.** A file database in the checkout needs nothing. A shared server
  needs one database per worktree, named after the worktree's folder, or
  `concurrency: 1`: two jobs on one test database break each other's runs.
- **Secrets.** If the tests fail in a fresh worktree for want of one, ask the user
  for a test-only value. Never hand agents a production secret or commit one.
- **Ports.** Agents get theirs from `ports` in `factory/config.json`, 5100 and up.
  Move `base` if the project uses those.

**`factory/config.json`.**

- `production_branch`: the user's answer. `base_branch` stays `develop`.
- `merge_method` stays `merge`: git flow keeps every branch visible. If
  `gh api repos/{owner}/{repo} --jq .allow_merge_commit` prints `false`, ask the
  user to allow merge commits.
- `protected_paths`: keep the entries. Add a path only when no job should ever
  change it, such as an encrypted secrets file. Don't add tests: features
  legitimately change them, and the code reviewer catches weakened ones.
- `concurrency`: suggest 1 until the user trusts the results.

**Agents.** Fill in the `<fill: ...>` lines from the code: what the app is for
(`intake.md`), its auth, payment and input hot spots (`reviewer-security.md`),
where its theme and shared components live (`reviewer-ui.md`), its kinds of
users (`reviewer-ux.md`) and what a human must always see (`approver.md`). For
that last one name real paths. You may add rules for the project's framework to
the lists. Don't change structure, file names, first-line formats, `##` headings
or the one-line replies: the scripts and the dashboard read them. For a project
with no interface, fill the UI and UX lines with "This project has no user
interface."

**Docs.** Draft them from what the code and tests really do. Never write down
behaviour you didn't see; what you're unsure of goes under `Open:` in
`docs/requirement.md`.

- `requirement.md`: the Vision is the user's answer. One `R-<n>` per behaviour a
  user can see, grouped by feature area, each tagged `(milestone: M0)`: it
  existed before the factory.
- `tech-stack.md`, `architecture.md`, `ui.md`, `conventions.md`: from the
  manifests, the folders, the entry points, the schema and the styles.
- `design/<area>.md`: one file per feature area with its data, its screens or
  interface, its rules with their `R-<n>`, and the names its tests depend on.
  List each in `design/README.md`.
- `adr/0001-docs-drive-the-factory.md`: set the date to today.
- `decision.md`, `milestones.md`, `progress.md`, `learnings.md`, `cost.md`, the
  `_template.md` files and `0000-template.md`: leave as they are.
- A new, empty project gets only the Vision and an empty design index.

**`VERSION` and `CHANGELOG.md`.** Create `VERSION` with the number of the latest
`vX.Y.Z` tag, or `0.0.0` without one, and a `CHANGELOG.md` holding `# Changelog`
and `## [Unreleased]`. Keep either if it exists.

**CI.** Make the project's workflows run on pull requests into both branches and
on pushes to `develop`. Change only the branch lists.

**`.gitignore`.** Add these two lines, and nothing else from `.claude/` or
`factory/`:

```gitignore
/factory/jobs/
/.worktrees/
```

**`CLAUDE.md`.** Claude Code loads it into every session and agent. If the
project keeps its instructions in `AGENTS.md`, make `CLAUDE.md` import it with a
line reading `@AGENTS.md`. Keep it short: what an agent can read from the code
doesn't belong here. Make sure it says:

- how to set up a fresh checkout;
- how to start the dev server on a given port and stop it, without clashing with
  a second server in the same checkout, and any asset build it needs first;
- if the app has sign-in, a **Dev sign-in** command that creates or finds a
  review account in the development database and prints its credentials. It must
  be impossible to run against production;
- **Verification**: each command in `factory/checks.sh` and what healthy output
  looks like, with the rule "Run them before you report a task done, and paste
  the output. If a test fails, fix the code, not the test.";
- the files besides `VERSION` that hold the version, if any, and how the project
  deploys.

Then add:

```markdown
## Docs

Docs in `docs/` are the source of truth, not chat history.

| Doc | Read it when |
|---|---|
| `docs/requirement.md` | You need to know what the product does, or whether a feature fits |
| `docs/tech-stack.md` | You pick a library or touch versions |
| `docs/architecture.md` | You add an entry point, a table or a module |
| `docs/conventions.md` | You write code, tests or a commit |
| `docs/ui.md` | You change anything visual |
| `docs/design/` (index in `README.md`) | You build in a feature area: the file and section your task names |
| `docs/tasks/<milestone>.md`, `docs/learnings.md` | You start a task |
| `docs/intent/<milestone>.md` | You need to know why a milestone exists |
| `docs/decision.md` | You are about to ask or choose something: it may be decided already |
| `docs/adr/` | You make or question a significant decision |
| `docs/milestones.md`, `docs/progress.md` | You plan, or tick a finished task |
| `docs/cost.md` | You need what the factory has cost, in money and time |
| `docs/sessions/` | You resume a task stopped mid-way |
| `docs/archive/` | Never for a task: closed milestones, history only |

## Workflow rules

- An ambiguous requirement gets options and a question, never a guess. Undecided items go under `Open:` in `docs/requirement.md`. In a factory job, intake asks through NEEDS-INFO and later steps record their calls under Assumptions.
- One task per session or factory job.
- Planning docs (`docs/requirement.md`, `docs/decision.md`, `docs/intent/`, `docs/design/`, `docs/adr/`, `docs/tasks/`) change only in `/factory plan` and `/factory close`, with a human. A task that needs one changed, or an architecture change, stops:
  BLOCKED — Task: <id> | Problem | Affects: design/<file>.md -> <section> | Options | No architecture changes have been made.
  A factory builder writes that as `STATUS: BLOCKED` with a `## Blocked` section in `build.md`.
- When something breaks, name the wrong layer (requirement, design, task or code) before fixing.
- Git flow, in `docs/conventions.md`: work on `feature/` or `factory/` branches from `origin/develop` and open a pull request. Never commit on or push to a shared branch. Only a human merges into production.
- Ask before pushing, deleting a branch or rewriting shared history. `/factory run`, `release` and `hotfix` are that permission for their own branches.
- Done = completion condition met, its tests added, `factory/checks.sh` passing, no file on the task's no-change list touched, the task ticked in `docs/progress.md`, and `docs/architecture.md` or `docs/ui.md` updated where the change made them wrong. Report each check as passed, failed or not run, never "passed" for "not run".

## Software factory

`/factory` plans, builds and releases: `plan M<n>` → `issues M<n>` → `run` → `close M<n>` → `release <x.y.z>`. Start Claude Code in the repo root, on an up-to-date `develop`: the factory reads its agents, config, checks and hook from there. State is in `factory/jobs/` (gitignored); `factory/bin/job` is its only writer. Dashboard: `cd factory && python3 -m http.server --bind 127.0.0.1`, then http://localhost:8000/dashboard.html.

Each job works in `.worktrees/<job-id>`, a full checkout of the repo. Exclude `.worktrees/` in any tool that runs from the root and doesn't read `.gitignore`.
```

If a linter, test runner or bundler scans the whole root, exclude `.worktrees/`
in its config now.

## 4. Verify

1. `bash factory/checks.sh` exits 0. If it fails, fix the script, not the
   project, or tell the user what is broken.
2. Commit the install, then run the checks the way the gate does, from a fresh
   worktree:

   ```bash
   root=$(git rev-parse --show-toplevel) dir=$(mktemp -d)
   git worktree add -q --detach "$dir/check" HEAD
   (cd "$dir/check" && bash "$root/factory/checks.sh"); echo "checks exit $?"
   git -C "$dir/check" status --porcelain
   git worktree remove --force "$dir/check"
   ```

   It must print `checks exit 0` and nothing from `status --porcelain`: a tracked
   file the checks rewrite would block every job.
3. `grep -rn '<fill' .claude factory docs CLAUDE.md` prints nothing.
4. `python3 -m json.tool factory/config.json` and
   `python3 -m json.tool .claude/settings.json` succeed.
5. `git check-ignore factory/jobs/x .worktrees/x` prints both paths.
6. `factory/bin/job queue` runs without an error.
7. The guard works. This prints a reason and `exit 2`:

   ```bash
   echo "{\"cwd\":\"$PWD\",\"tool_input\":{\"command\":\"git push origin develop\"}}" | factory/bin/guard; echo "exit $?"
   ```

## 5. Hand over

Show the user what changed. Ask to push `feature/install-factory` and open its
pull request into `develop`. If they chose to protect production, add the ruleset
now:

```bash
gh api repos/{owner}/{repo}/rulesets --method POST --input - <<'EOF'
{"name": "Production", "target": "branch", "enforcement": "active",
 "conditions": {"ref_name": {"include": ["refs/heads/<production>"], "exclude": []}},
 "rules": [{"type": "deletion"}, {"type": "non_fast_forward"},
  {"type": "pull_request", "parameters": {"required_approving_review_count": 0,
   "allowed_merge_methods": ["merge"],
   "dismiss_stale_reviews_on_push": false, "require_code_owner_review": false,
   "require_last_push_approval": false, "required_review_thread_resolution": false}}]}
EOF
```

Then tell the user, in a few lines:

- Read the drafted docs and correct them in that pull request: every job builds
  from them. Merge it, and update the local `develop`.
- `/factory plan M1` starts the first milestone. Bugs and small changes can go
  straight in as issues labeled `factory`.
- The factory merges what it approves into `develop`. The rest waits, labeled
  `factory:needs-human`. Nothing reaches production until they merge a release
  pull request.
- What you chose for the database, the secrets and `concurrency`.
- The installed factory files are GPLv3, with the license and their origin in
  `factory/LICENSE` and `factory/NOTICE.md`. That matters if they distribute the
  repository; keep both files.
- Intake runs on Fable once per issue. Depending on their plan it can bill to
  usage credits.

## Upgrade

For a project that already runs an earlier edition of this factory, including
`software-factory-rails` and the ZazenCodes original. The aim is new scripts and
prompts, with everything the project decided for itself kept.

### U0. Check

The first three checks of step 0 apply. Then:

- **No job is under way.** Run `factory/bin/job summary` in the main checkout.
  Every job must be `merged` or `rejected`. Jobs in any other stage were started
  by the old prompts: list them and ask the user to finish or reject them first,
  with the old edition.
- **Which edition is it?** Compare `factory/bin/`, `factory/dashboard.html` and
  `.claude/skills/factory/` with the history of the repository it came from, and
  find the commit that matches best. If none is available, ask the user. That
  commit is the **old edition** below.
- **What did the project change?** Diff its factory files against the old edition.
  A change to a script in `factory/bin/` needs the user's decision: show each one,
  say whether this edition already covers it, and ask whether to carry it over.
- **Does it use git flow?** If `base_branch` in `factory/config.json` isn't
  `develop`, tell the user this edition needs a `develop` branch and a production
  branch, and ask before doing step 1. Without their yes, stop here. List the
  open pull requests into the old base branch too, and ask whether to move them
  to `develop` (`gh pr edit <n> --base develop`): merged as they are, they would
  go straight to production.
- **Is `.claude/settings.json` untracked?** Then the user's pull after the merge
  would refuse to overwrite it. Show it and ask: move it to
  `.claude/settings.local.json`, which stays theirs, or merge it into the tracked
  file.

Ask the questions of step 0 that the project's files don't answer.

### U1. Work beside the user's checkout

Do what is missing from step 1. Then, instead of its branch:

```bash
git fetch origin
git worktree add --no-track .worktrees/upgrade-factory -b feature/upgrade-factory origin/develop
```

If `.worktrees/` isn't gitignored yet, use a directory outside the project.
Everything below happens in that worktree. `factory/jobs/` stays in the main
checkout and is never touched: it is the project's history.

### U2. Update

Go through the first list of step 2:

| Files | What to do |
|---|---|
| `factory/bin/`, `factory/dashboard.html`, `factory/NOTICE.md`, `.claude/skills/factory/` | Replace. Then put back the script changes the user chose to keep |
| `factory/LICENSE` | Copy it, as in step 2 |
| `factory/checks.sh` | Keep the project's |
| `factory/config.json` | Keep the project's values. Add the keys, `protected_paths` entries and prices it lacks |
| `.claude/settings.json` | Merge, as in step 2 |
| `.claude/agents/` (the eight listed) | Replace, then fill in as below |

Leave every other agent, skill and command in `.claude/` alone.

**Agents.** Fill each `<fill: ...>` from the code and docs as they are today, not
from the old text: the old lines describe the project on the day it was
installed, and may say it has no accounts when it now does. Carry over every rule
the project added itself, and the framework rules of the old edition that this
one left out, such as those for Rails, Hotwire and Tailwind.

**Docs.** If the project has the docs system, change only the rules of the
workflow:

- add `docs/intent/_template.md`, `docs/decision.md` and `docs/cost.md` if they are
  missing. The next job adds the old jobs to a new `docs/cost.md`;
- `docs/conventions.md` and `docs/milestones.md`: bring the branch rules and the
  description of a milestone in line with the templates;
- `CLAUDE.md`: replace its software factory section with the one in step 3, add
  the `docs/intent/`, `docs/decision.md` and `docs/cost.md` rows, and correct the rules on planning docs, merging and
  asking. If those sections are in `AGENTS.md`, change them there.

Leave requirements, design, tasks, progress, learnings and the archive alone. If
one of them is wrong, tell the user; don't fix it here. A project without the docs
system gets it now: the second list of step 2, drafted as in step 3. Product facts
that `CLAUDE.md` or `AGENTS.md` held move into those docs, so each is stated once.

Create `VERSION`, `CHANGELOG.md` and the `.gitignore` lines if they are missing.

### U3. Verify

All of step 4, with `root` as the worktree. Then check that the new scripts read
the old jobs, on a copy:

```bash
main=$(dirname "$(git rev-parse --path-format=absolute --git-common-dir)")
cp -R "$main/factory/jobs" factory/jobs && factory/bin/job summary; rm -r factory/jobs
```

Every old job is listed with its stage. Costs show as `$0.00` here, because they
are looked up by the folder the script runs in.

### U4. Hand over

As in step 5, with `feature/upgrade-factory`. Also tell the user:

- which lines in the agents were out of date and what they say now, and the
  must-see list in `approver.md`, which they should read;
- which script changes were kept and which were dropped;
- jobs can no longer change the factory's own files: that now takes a pull
  request of theirs;
- after merging: update the local `develop`, then
  `git worktree remove .worktrees/upgrade-factory`, and restart Claude Code so it
  loads the new agents and the hook.
