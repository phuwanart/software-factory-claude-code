# Releases and hotfixes

`factory/bin/release` does every git step: branches, `VERSION`, `CHANGELOG.md`,
the tag and the merge back. Never do one of those by hand. **Only the user
merges into the production branch**, by merging the pull request on GitHub.
That merge is the approval: don't ask for it in chat instead, and never merge
it for them.

When the script refuses, its message says why. `ready` and `finish` are safe to
run again once the cause is fixed.

## /factory release <x.y.z>

Without a version, look at what merged since the last tag and offer the next
patch, minor and major with the AskUserQuestion tool, your pick first.

1. If jobs are still running or a milestone is half merged, say so and ask
   whether to release anyway: a release takes everything on the base branch.
2. `factory/bin/release start <x.y.z>`. It prints the worktree and the draft pull
   request.
3. In the worktree, tidy the new section of `CHANGELOG.md`: group the lines,
   write them for the people who use the app, drop the ones they don't care
   about. If `CLAUDE.md` names other files that hold the version, such as a
   package manifest, update them. Commit. Only fixes go on this branch besides
   that; a feature waits for the next release.
4. Show the user the section and ask whether it is right.
5. `factory/bin/release ready <x.y.z>`. If the checks fail, fix the cause on the
   release branch, commit, and run it again.
6. Give the user the pull request's link and stop. Ask them to merge it with a
   merge commit and tell you when it's done.
7. `factory/bin/release finish <x.y.z>`. Report the tag and the merge back. The
   factory doesn't deploy: say so, and point at how the project deploys if
   `CLAUDE.md` says.

## /factory hotfix <x.y.z> <what is broken>

For a bug in production that can't wait for the next release. Anything else is
an issue on the base branch.

1. `factory/bin/release hotfix <x.y.z> "<one line on the fix>"`, with the next
   patch version. The branch starts from production, so it carries nothing
   unreleased.
2. In the worktree, find the cause before changing anything. Write a test that
   fails because of the bug, run it, and commit it. Then make the smallest fix
   at the cause, without touching that test, and commit it.
3. Show the user the diff and the test's result before and after. Offer the
   `reviewer-code` agent, and `reviewer-security` when it touches one of its
   topics, for a second look.
4. Go on from step 5 of the release above. If a release branch is open, its next
   `factory/bin/release ready` picks the fix up.
