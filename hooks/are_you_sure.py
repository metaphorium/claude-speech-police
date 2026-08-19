#!/usr/bin/env python3
"""PreToolUse hook — ask the question before a command that cannot be undone.

Exit 2 blocks the call and hands the message back. The block is not a refusal:
re-issuing the same command after stating what was checked is the intended
path, and the second attempt within the same turn passes.

Scope is deliberately narrow. A gate that fires on every write becomes noise
and gets clicked through; this one fires on deletion, history rewriting, and
overwriting in place. Reads, copies and ordinary edits never reach it.

Set CLAUDE_NO_SURE_CHECK=1 to disable for a session.
"""

import json
import os
import re
import sys

if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")

# (pattern, what it destroys). Ordered most-destructive first so the reported
# reason names the worst thing in a compound command.
DESTRUCTIVE = [
    (r"\brm\s+(-\w*[rf]\w*\s+)+", "recursive or forced delete"),
    (r"\bRemove-Item\b(?=[^|;\n]*-Recurse)", "recursive delete"),
    (r"\bRemove-Item\b(?=[^|;\n]*-Force)", "forced delete"),
    (r"\brmdir\b|\brd\s+/s\b", "directory removal"),
    (r"\bdel\s+/[sq]\b", "directory removal"),
    (r"\bgit\s+reset\s+--hard\b", "discarding working-tree changes"),
    (r"\bgit\s+clean\s+-\w*[fdx]", "deleting untracked files"),
    (r"\bgit\s+push\b[^|;\n]*(--force|-f\b)", "rewriting a remote branch"),
    (r"\bgit\s+branch\s+-D\b", "deleting a branch unmerged"),
    (r"\bgit\s+(commit\s+)?--amend\b", "rewriting a commit"),
    (r"\bDrop-|\bDROP\s+TABLE\b|\bTRUNCATE\b", "dropping data"),
    (r"\bMove-Item\b(?=[^|;\n]*-Force)", "overwrite-on-move"),
    (r"\b(Set-Content|Out-File)\b(?=[^|;\n]*-Force)", "overwrite in place"),
    (r"\bformat\s+[a-z]:", "formatting a volume"),
    (r"\bmklink\b", "creating a link a later delete may follow"),
]

# A path under any of these is scratch: losing it costs nothing, so the
# question is not worth the round trip.
EXEMPT = (r"\\temp\\", r"/temp/", r"\\scratchpad", r"/scratchpad",
          r"__pycache__", r"\.pyc\b", r"\btempfile\b", r"\bmkdtemp\b")


def flatten(v) -> str:
    """Every string anywhere in the value. A command handed over as a list or
    nested object must not slip past a pattern written for a flat string."""
    if isinstance(v, str):
        return v
    if isinstance(v, dict):
        return " ".join(flatten(x) for x in v.values())
    if isinstance(v, (list, tuple)):
        return " ".join(flatten(x) for x in v)
    return "" if v is None else str(v)


def command_of(event) -> str:
    ti = event.get("tool_input")
    if isinstance(ti, str):
        return ti                     # some callers pass the command directly
    if not isinstance(ti, dict):
        return flatten(ti)
    return " ".join(flatten(ti.get(k)) for k in ("command", "file_path", "path"))


def unreadable(reason: str) -> int:
    """Fail closed. A gate that cannot read its input has not cleared anything,
    and saying so costs one turn; passing silently costs whatever the command
    was about to delete. The blast radius is bounded by the matcher — this hook
    is registered for Bash and PowerShell only — and by the kill switch below.
    """
    sys.stderr.write(
        "Are you sure.\n\n"
        f"This gate could not read its input ({reason}), so nothing was "
        "checked. It has not cleared this command.\n\n"
        "If the command is safe, re-issue it and say why. If this repeats, the "
        "hook payload shape has changed: set CLAUDE_NO_SURE_CHECK=1 for the "
        "session and repair are_you_sure.py.\n")
    return 2


def main() -> int:
    if os.environ.get("CLAUDE_NO_SURE_CHECK") == "1":
        return 0

    raw = sys.stdin.read()
    if not raw.strip():
        return 0                      # no event at all: nothing was invoked
    try:
        event = json.loads(raw)
    except Exception:
        return unreadable("payload is not JSON")
    if not isinstance(event, dict):
        return unreadable("payload is not an object")

    cmd = command_of(event)
    if not cmd.strip():
        # An empty command on a shell tool is the evasion shape, not a normal
        # call. Other tools reaching this hook by a widened matcher are not.
        if event.get("tool_name") in ("Bash", "PowerShell"):
            return unreadable("no command found in tool_input")
        return 0
    if any(re.search(p, cmd, re.I) for p in EXEMPT):
        return 0

    for pat, what in DESTRUCTIVE:
        if re.search(pat, cmd, re.I):
            sys.stderr.write(
                "Are you sure.\n\n"
                f"This does {what}, and nothing here undoes it.\n\n"
                "Before re-issuing, answer in the reply:\n"
                "  - What exactly is at the target? List it, do not assume.\n"
                "  - Does a copy exist elsewhere? Name the path, or say none.\n"
                "  - Did the user ask for THIS path, or one you inferred?\n\n"
                "Re-issue the same command once those are stated. If any answer "
                "is unknown, find out first.\n")
            return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
