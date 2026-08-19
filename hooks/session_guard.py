#!/usr/bin/env python3
"""SessionStart hook — hand back last session's style tally, once.

speech_police.py records register faults instead of blocking on them, because
a blocked reply costs a visible second draft and a rewrite mid-conversation.
The trade is that nothing is said at the time. This repays it: the counts
arrive once, at the start of the next session, where they cost one short block
and nothing gets rewritten.

Reads style-log.txt, prints a tally with a few examples, then clears the file.
Prints nothing when the log is empty, so a clean session starts clean.
"""

import os
import pathlib
import sys

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

HOME = pathlib.Path(os.environ.get("CLAUDE_CONFIG_DIR")
                    or pathlib.Path.home() / ".claude")
LOG = HOME / "style-log.txt"
EXAMPLES = 3


def main() -> int:
    try:
        if not LOG.exists():
            return 0
        lines = [l.strip() for l in
                 LOG.read_text(encoding="utf-8", errors="ignore").splitlines()
                 if l.strip()]
        if not lines:
            return 0

        counts = {}
        for line in lines:
            kind = line.split(":", 1)[0].strip()
            counts[kind] = counts.get(kind, 0) + 1

        print("SPEECH POLICE — last session")
        tally = ", ".join(f"{k} x{v}" for k, v in
                          sorted(counts.items(), key=lambda kv: -kv[1]))
        print(f"  {len(lines)} style faults recorded: {tally}")
        for line in lines[-EXAMPLES:]:
            print("    e.g. " + line[:110])
        print("  Rules live in rules/speech-profile.md")
        LOG.unlink()
    except Exception as e:                # never break a session start
        print(f"SPEECH POLICE — guard error: {e}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
