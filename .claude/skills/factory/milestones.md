# Planning and closing a milestone

Both are done by you with the user, on a branch, and end as a pull request into
the base branch that the user merges. The factory's jobs can't edit planning
docs, so this is the only place they change. `<base>` is `base_branch` in
`factory/config.json`.

Work in a worktree, so the user's checkout stays theirs:

```bash
git fetch origin
git worktree add --no-track .worktrees/<slug> -b feature/<slug> origin/<base>
```

`<slug>` is `plan-m<n>` or `close-m<n>`. If the branch already exists, resume
it instead: read what is there and go on from the first step that isn't done.
Start every Bash command with `cd <worktree> && ` and give the file tools
absolute paths under it.

## /factory plan M<n>

Every step feeds the next. Ask the user with the AskUserQuestion tool, a few
questions at a time, and only what the docs and the code don't answer. When
they leave something open, record it under `Open:` in `docs/requirement.md`:
never fill the gap with a guess.

1. **Read** `docs/requirement.md`, `docs/milestones.md`, `docs/learnings.md`,
   `docs/decision.md`, `docs/design/README.md` and the design files of the area. If `M<n>` is
   already planned or closed, say so and ask what they want changed.
2. **Intent.** Talk until the idea is concrete: the problem and who has it, what
   is true when it is solved, who and what is affected, what must not change.
   Write `docs/intent/M<n>.md` from `docs/intent/_template.md`. Show it and ask
   the user to accept or correct it. Set `Status: accepted` only after they do,
   and don't go on before that.
3. **Requirements and design.** Add an `R-<n>` line per behaviour to
   `docs/requirement.md`, tagged `(milestone: M<n>)`, and rewrite the sections
   of `docs/design/` it changes in place. A decision that is hard to undo, or a
   new dependency, gets an ADR from `docs/adr/0000-template.md`. Any
   other choice the user makes between real options, or an `Open:` item they
   answer, gets a row with its reason in `docs/decision.md`. Name what
   touches security, privacy, money or other people's data, and ask the user to
   decide each one.
4. **Milestone.** Add its entry to `docs/milestones.md` under Open: goal, scope,
   done-when, and a short demo script.
5. **Tasks.** Write `docs/tasks/M<n>.md` from `docs/tasks/_template.md`. One task
   is one change that can be built, tested and reviewed as one pull request.
   Order them so each builds on what is merged; when two touch the same files,
   say in the later one that it needs the earlier one merged. Every `R-<n>` of
   the milestone belongs to a task, and every completion condition can be
   checked by someone who only has the repo. Headings are exactly
   `## M<n>-T<k> — <summary>`, with an em dash: `factory/bin/issues` reads them.
6. **Progress.** Add the milestone's unticked lines to `docs/progress.md`,
   `- [ ] M<n>-T<k> <summary>`, with a blank line between them.
7. **Check it cold.** Read the task file as a builder who never saw this
   conversation. Fix every place they would have to guess.
8. **Hand over.** Commit, ask to push, and open the pull request into `<base>`
   with the intent's Outcome as its body. Tell the user that merging it approves
   the plan, and that `/factory issues M<n>` comes next.

## /factory close M<n>

1. Run `git fetch origin` and read `docs/progress.md` on `origin/<base>`. If a
   task isn't ticked, list it with its job's state and stop: finish it, or
   plan it out of the milestone first.
2. Run `factory/checks.sh` in the worktree, and walk the milestone's done-when
   list. Report each line as passed, failed or not run, with the evidence. Give
   the user the demo script to try and ask whether the milestone is done.
3. Find where the code left the design: compare `docs/design/` and
   `docs/architecture.md` with what was built. For each difference ask whether
   the docs or the code should change. Fix the docs here; code becomes an issue.
   Record what they chose, and why, as in step 3 of planning.
4. Learn from the jobs. `factory/bin/job summary` shows rounds and cost; the
   milestone's jobs have `m<n>-t<k>` in their id. For each job with more than
   one round, or that went to a human, read why in its folder. Report how many
   merged in the first round. Propose, and add only what the user agrees to:
   - a line in `docs/learnings.md` for what will matter again;
   - a line in `CLAUDE.md` for a mistake agents made twice;
   - a check in `factory/checks.sh` for a mistake a script can catch, which is
     stronger than a line in a prompt.
5. Run `<repo>/factory/bin/job cost <worktree>/docs/cost.md`, with the main
   checkout's script, where the jobs are: it adds the finished jobs that a
   person merged or rejected. Never edit its table by hand. Tell the user the
   milestone's total and the project's, in money and time.
6. Move the milestone's entry, with a Closed note, to
   `docs/archive/milestones.md`, its task file to `docs/archive/tasks/` and its
   intent to `docs/archive/intent/`. Add its row under Closed in
   `docs/milestones.md` and take its lines out of `docs/progress.md`.
7. Commit, ask to push, and open the pull request. Ask whether to release now
   (`/factory release <x.y.z>`).

After the user merges either pull request, remove its worktree and branch.
