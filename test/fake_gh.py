#!/usr/bin/env python3
"""A stand-in for `gh` backed by a JSON file and a real bare origin.

`gh pr merge` and `merge_pr` make a real merge commit on that origin, so tests
see the same history GitHub would leave. Unknown calls fail loudly.
"""

import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

LISTS = {"--add-label", "--remove-label"}
FLAGS = {"--draft", "--merge", "--undo"}


def load(state):
    return json.loads(state.read_text())


def git(cwd, *args):
    return subprocess.run(["git", *args], cwd=cwd, check=True, capture_output=True, text=True).stdout.strip()


def merge_pr(state, number):
    db = load(state)
    pr = next(p for p in db["prs"] if p["number"] == number)
    with tempfile.TemporaryDirectory() as tmp:
        git(tmp, "clone", "-q", db["origin"], "c")
        clone = f"{tmp}/c"
        git(clone, "switch", "-q", pr["base"])
        git(clone, "merge", "-q", "--no-ff", f"origin/{pr['head']}",
            "-m", f"Merge pull request #{number} from o/{pr['head']}", "-m", pr["title"])
        git(clone, "push", "-q", "origin", pr["base"])
        pr["mergeCommit"] = {"oid": git(clone, "rev-parse", "HEAD")}
    pr["state"], pr["isDraft"] = "MERGED", False
    state.write_text(json.dumps(db))


def main(argv):
    state = Path(os.environ["FAKE_GH"])
    db = load(state)
    db["calls"].append(argv)
    state.write_text(json.dumps(db))
    words, opts, i = [], {}, 0
    while i < len(argv):
        if argv[i] in FLAGS:
            opts[argv[i]] = True
        elif argv[i].startswith("--"):
            opts[argv[i]] = argv[i + 1]
            i += 1
        else:
            words.append(argv[i])
        i += 1
    if words == ["api", "user"]:
        return print("operator")
    kind, action, *rest = words
    items = db["prs"] if kind == "pr" else db["issues"]
    item = next((x for x in items if rest and str(x["number"]) == rest[0]), None)
    if action == "create" and kind == "pr":
        number = len(items) + 1
        if any(p["head"] == opts["--head"] and p["base"] == opts["--base"] and p["state"] == "OPEN" for p in items):
            sys.exit("a pull request for this branch already exists")
        items.append({"number": number, "url": f"https://github.com/o/r/pull/{number}", "state": "OPEN",
                      "isDraft": "--draft" in opts, "base": opts["--base"], "head": opts["--head"],
                      "title": opts["--title"], "body": opts["--body"], "mergeCommit": None})
        print(items[-1]["url"])
    elif action == "list" and kind == "pr":
        want = opts.get("--state", "open").upper()
        print(json.dumps([p for p in items if p["head"] == opts["--head"] and want in {"ALL", p["state"]}
                          and opts.get("--base", p["base"]) == p["base"]]))
    elif action == "list":
        print(json.dumps([x for x in items if x["state"] == "OPEN"]))
    elif action == "view":
        print(json.dumps(item))
    elif action == "ready":
        item["isDraft"] = False
    elif action == "merge":
        if item["isDraft"]:
            sys.exit("the pull request is a draft")
        return merge_pr(state, item["number"])
    elif action not in {"edit", "comment"}:
        sys.exit(f"fake gh: {argv}")
    state.write_text(json.dumps(db))


if __name__ == "__main__":
    main(sys.argv[1:])
