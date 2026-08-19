#!/usr/bin/env python3
"""Point the clone URLs at your GitHub account, then stage the push.

    python scripts/set_owner.py YOUR-USERNAME
    python scripts/set_owner.py YOUR-USERNAME --repo my-fork-name

Rewrites the placeholder in README.md and docs/Install.md, adds the git remote
if it is missing, and prints the two commands that publish it. It does not
push: that needs your credentials, which belong to you.
"""

import argparse
import pathlib
import re
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
PLACEHOLDER = "YOUR-USERNAME"
FILES = ["README.md", "docs/Install.md"]


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("owner", help="your GitHub username or org")
    ap.add_argument("--repo", default="claude-speech-police",
                    help="repository name (default: claude-speech-police)")
    a = ap.parse_args()

    if not re.fullmatch(r"[A-Za-z0-9](?:[A-Za-z0-9-]{0,37}[A-Za-z0-9])?", a.owner):
        sys.exit(f"'{a.owner}' is not a valid GitHub username.")

    changed = []
    for rel in FILES:
        p = ROOT / rel
        if not p.exists():
            continue
        s = p.read_text(encoding="utf-8")
        if PLACEHOLDER not in s:
            continue
        p.write_text(s.replace(PLACEHOLDER, a.owner), encoding="utf-8")
        changed.append(rel)

    print(f"owner set to {a.owner}")
    for c in changed:
        print(f"  rewritten  {c}")
    if not changed:
        print("  no placeholder found; the URLs were already set")

    url = f"https://github.com/{a.owner}/{a.repo}"
    remotes = subprocess.run(["git", "remote"], cwd=ROOT,
                             capture_output=True, text=True).stdout.split()
    if "origin" in remotes:
        print(f"  remote origin already set")
    else:
        subprocess.run(["git", "remote", "add", "origin", url + ".git"], cwd=ROOT)
        print(f"  remote origin -> {url}.git")

    print(f"\nCreate the empty repository at {url} , then:")
    print(f"\n  git add -A && git commit -m \"Point URLs at {a.owner}\"")
    print(f"  git push -u origin main\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
