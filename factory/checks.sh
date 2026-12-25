#!/usr/bin/env bash
# The repo's checks. Exit 0 only when the branch is fit to review.
#
# The gate runs this script from the main checkout with the job's worktree as
# the working directory. Keep it fast, deterministic and non-interactive: no
# watch modes, no prompts, nothing that rewrites tracked files.
#
# This is the Rails default: the deterministic steps of a stock Rails 8
# `config/ci.rb` (bin/ci), minus `bin/setup`, which clears logs and can start a
# server.
# Each step runs only if the app has that binstub. Tailor it to the project:
# add `bin/rails test:system`, `yarn build`, extra linters, whatever its CI
# runs.
set -euo pipefail

export RAILS_ENV=test
# A fresh worktree has no config/master.key. Test env doesn't need one unless
# the app reads credentials in tests; then provide a test-only key here.

bundle check >/dev/null || bundle install --quiet

[ -x bin/rubocop ]       && bin/rubocop --format quiet
[ -x bin/brakeman ]      && bin/brakeman --quiet --no-pager --exit-on-warn --exit-on-error
# bin/bundler-audit and bin/importmap audit are left out on purpose: their
# result depends on today's advisory feed, not on the branch, so a new CVE would
# fail every job. Run them in CI or on a schedule instead.

# db:prepare creates the worktree's own test database (SQLite: storage/test.sqlite3)
# from db/schema.rb. In test env it neither re-dumps the schema nor loads seeds.
bin/rails db:prepare
bin/rails test

