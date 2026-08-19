---
tags: [setup]
---

# Install

Needs Python 3.8+ and Claude Code.

```bash
git clone https://github.com/YOUR-USERNAME/claude-speech-police
cd claude-speech-police
python install.py
```

Windows users can run `.\install.ps1` instead. Both do the same work.

## What it touches

| Path | What lands there |
|---|---|
| `~/.claude/hooks/` | four Python files, see [[Hooks]] |
| `~/.claude/rules/` | `markers.md` and `speech-profile.md`, see [[The Markers]] |
| `~/.claude/settings.json` | three hook registrations, merged into what is already there |

If `CLAUDE_CONFIG_DIR` is set, everything goes there instead.

Nothing is overwritten. The installer reads your existing `settings.json`,
adds only the entries that are missing, and writes it back. Registrations you
already have are left alone.

## It verifies rather than reports

```
ok  8dcdf53e  speech_police.py
ok  6a2bd952  session_guard.py
ok  d074c89b  tool_directive.py
ok  39699455  are_you_sure.py
ok  0e67c242  markers.md
ok  7515ac92  speech-profile.md
census rows: 10
ok  registered  Stop -> speech_police.py
ok  registered  SessionStart -> session_guard.py
ok  registered  UserPromptSubmit -> tool_directive.py

verified: everything landed
```

Each landed file is hashed and compared to the source. The census probe loads
the gate and counts the marker table, because a gate that cannot read its
census would block every reply.

## Options

| Command | What it does |
|---|---|
| `python install.py` | install and verify |
| `python install.py --verify` | check without changing anything |
| `python install.py --with-guard` | also arm the [[Destructive Command Gate]] |
| `python install.py --uninstall` | remove hooks and settings entries, keep rules |
| `python tests/run_tests.py` | 60 checks against the repo copy |

Restart Claude Code, or open a new session, for the hooks to load.

---

Next: [[What Blocks and What Logs]] · Related: [[Hooks]], [[Configure]]
