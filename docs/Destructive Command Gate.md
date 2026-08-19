---
tags: [hook, optional]
---

# Destructive Command Gate

`are_you_sure.py` on `PreToolUse`, matcher `Bash|PowerShell`. Off by default,
because it will interrupt you. Arm it with:

```bash
python install.py --with-guard
```

## What it stops

Recursive and forced deletes, `rmdir`, `git reset --hard`, `git clean -fd`,
force pushes, branch deletes, `--amend`, overwrite-on-move, `Set-Content
-Force`, `DROP TABLE`, `TRUNCATE`, volume formats, and `mklink`.

It flattens nested arguments before matching, so a command handed over as
`["rm", "-rf", "/path"]` is seen the same as the string form.

## What it asks

```
Are you sure.

This does recursive delete, and nothing here undoes it.

Before re-issuing, answer in the reply:
  - What exactly is at the target? List it, do not assume.
  - Does a copy exist elsewhere? Name the path, or say none.
  - Did the user ask for THIS path, or one you inferred?
```

Claude answers the three questions and re-issues the same command. The gate is
stateless, so it fires again on the next matching command; that is intended.

## Exemptions

Paths under temp, scratch, `__pycache__`, and `.pyc` files pass without a
question. Ordinary reads, copies, listings and commits never reach it.

## It fails closed

If the payload is unreadable — not JSON, not an object, a shell tool with no
command — it blocks and says why, rather than waving the command through. An
earlier version failed open, which meant a malformed event silently skipped the
question entirely.

Three guards keep that from becoming a lockout: empty stdin returns 0, a
non-shell tool with no command returns 0, and `CLAUDE_NO_SURE_CHECK=1`
overrides everything before stdin is even read.

---

Related: [[Hooks]], [[Install]], [[Configure]]
