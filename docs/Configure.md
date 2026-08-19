---
tags: [setup]
---

# Configure

Everything is markdown and regex. Nothing is compiled, nothing is hidden.

## Turn it off

```bash
export CLAUDE_NO_SPEECH_CHECK=1     # the gate
export CLAUDE_NO_DIRECTIVE=1        # the per-turn line
export CLAUDE_NO_SURE_CHECK=1       # the destructive-command gate
```

Per session, no uninstall needed.

## Change the markers

Edit the table in `rules/markers.md`. Read from disk on every check, so a
change lands on the next reply. See [[The Markers#Replacing them]].

## Loosen the sourcing check

In `hooks/speech_police.py`:

```python
if len(unsourced) >= 3:      # raise it, or delete the block entirely
```

## Add or remove a banned phrase

The pattern lists are near the top of `hooks/speech_police.py`, each with a
comment explaining what it is for:

```python
PADDING = re.compile(
    r"\blet me (?:be clear|explain|walk you through)\b|"
    r"\bcircle back\b|"                # <- yours here
    ...
```

Delete a line to allow it. There is nothing else to update.

## Change what blocks versus what logs

In `main()`, checks append to one of two lists:

```python
problems.append(...)     # blocks the turn
advisory.append(...)     # records to style-log.txt
```

Move a check between them by changing the list it appends to.

## Add a trigger

At the bottom of `TRIGGERS` in `hooks/tool_directive.py`:

```python
(r"\bdeploy\b|\bship it\b", "/deploy-checklist",
 "run the pre-deploy checks before touching production"),
```

Keep it narrow. A pattern that fires on every third message stops being read.

## Point it at a different config directory

```bash
export CLAUDE_CONFIG_DIR=/path/to/config
```

The installer, the gate and the guard all honour it.

---

Related: [[Checks]], [[Hooks]], [[Install]]
