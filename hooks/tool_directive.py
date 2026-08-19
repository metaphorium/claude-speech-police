#!/usr/bin/env python3
"""UserPromptSubmit hook — say almost nothing, unless the prompt earns it.

Whatever this prints becomes context for the turn, on every single message.
A static capability list is billed on every turn and read on none of them: an
earlier version of this file printed 2.3 KB per turn and was read past for an
entire session. What cannot become wallpaper is a line that appears ONLY when
its condition is met.

The payload carries `prompt`, so a recommendation is matched against the user's
own words. On a turn that matches nothing this prints one line.

Add your own triggers at the bottom of TRIGGERS. Keep them narrow: a pattern
that fires on every third message is a pattern nobody reads.

Set CLAUDE_NO_DIRECTIVE=1 to suppress for a session.
"""

import json
import os
import re
import sys

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

# The one standing line. `ultrathink` is a keyword Claude Code recognises in a
# prompt to request deeper reasoning on that turn; naming it once keeps it in
# reach without a menu.
STANDING = ("ultrathink is available: type it to request deeper reasoning on "
            "a turn. Nothing else is preloaded.")

# (pattern, name, what to do). Fires only when the user's words meet the
# condition. Everything here ships with Claude Code; nothing needs installing.
TRIGGERS = [
    (r"\bsearch\b|\blook up\b|\bcurrent (price|version|status)\b|"
     r"\blatest\b.{0,20}\b(docs|release|version)\b|\bwhat does .{0,30} cost\b|"
     r"\bresearch\b", "WebSearch / WebFetch",
     "answer from a fetched source, never from memory; cite the URL"),
    (r"\breview (this|the|my) (code|diff|change|pr)\b|\bbefore (i|we) merge\b|"
     r"\bcode.?review\b", "/code-review",
     "run the review rather than reading the diff by eye"),
    (r"\bsecurity\b.{0,20}\b(check|review|audit)\b|\bvulnerab", "/security-review",
     "run the security review on the pending changes"),
    (r"\bsimplif|\brefactor this\b|\bclean (this|it) up\b", "/simplify",
     "apply the reuse and simplification pass"),
    (r"\bschedule\b|\bevery (morning|day|hour)\b|\bremind me\b|\bcron\b",
     "/schedule or /loop",
     "set the recurring task rather than doing it once by hand"),
    (r"\bhow much context\b|\btoken (cost|usage)\b|\bcontext window\b",
     "/context", "read the real breakdown instead of estimating it"),
    (r"\bdiagram\b|\bchart\b|\bvisuali[sz]e\b|\bmock ?up\b|\bwireframe\b",
     "Artifact", "produce the visual, not a description of one"),
    (r"\bhow (does|do) .{0,40}connect\b|\barchitecture of\b|"
     r"\bknowledge graph\b|\bgraphify\b", "graphify (optional skill)",
     "answer from the knowledge graph rather than by reading files one by one"),
    (r"\bare you sure\b|\breally\?|\byou sure\b|\bprove it\b|"
     r"\bis that (true|right)\b|\bdouble.?check\b", "re-derive, do not repeat",
     "split every claim into verified / repeated / inferred, and re-run "
     "whatever was only repeated"),

    # --- add your own below ---
]


def matched(prompt: str) -> str:
    """A directed block for whatever the user's words triggered."""
    if not prompt:
        return ""
    hits = [(name, what) for pat, name, what in TRIGGERS
            if re.search(pat, prompt, re.I)]
    if not hits:
        return ""
    lines = ["", "!! MATCHED — these conditions are met by the prompt. Use "
                 "them now, before replying, without announcing that you are "
                 "about to:"]
    lines += [f"     {name}  —  {what}" for name, what in hits]
    return "\n".join(lines)


def main() -> int:
    # Standing rules belong in CLAUDE.md and rules/speech-profile.md, which
    # load once at session start. Repeating them here bills the same text on
    # every message.
    if os.environ.get("CLAUDE_NO_DIRECTIVE") == "1":
        return 0
    prompt = ""
    try:
        prompt = str((json.loads(sys.stdin.read()) or {}).get("prompt") or "")
    except Exception:
        pass                      # never let a parse failure suppress the rest
    print(STANDING)
    try:
        block = matched(prompt)
    except Exception:
        block = ""                # a bad regex must not break the hook
    if block:
        print(block)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
