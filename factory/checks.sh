#!/usr/bin/env bash
# The repo's checks. Exit 0 only when the branch is fit to review.
#
# The gate runs this script from the main checkout with the job's worktree as
# the working directory. Keep it fast, deterministic and non-interactive: no
# watch modes, no prompts, nothing that rewrites tracked files, and nothing
# whose result depends on the day (such as a dependency advisory feed).
#
# INSTALL.md replaces the lines after `set` with this project's real commands:
# install dependencies, then lint, typecheck, tests and build.
set -euo pipefail

echo "factory/checks.sh has no checks yet. Add this repo's lint, typecheck, test and build commands." >&2
exit 1
