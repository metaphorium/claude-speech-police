---
tags: [hook, reference]
---

# Hooks

Four files. Three registered by default, one optional.

## speech_police.py — Stop

Runs after Claude finishes a reply. Reads the whole turn from the transcript:
your message, every tool result, and the final text. Applies [[Checks]].

Returns 2 for a claim fault, which sends the message back and forces a rewrite.
Records a register fault to `style-log.txt` and returns 0.

The whole turn matters because of the figure check: a number in the reply has
to appear in something the turn actually produced. That is only knowable with
the tool results in hand.

Kill switch: `CLAUDE_NO_SPEECH_CHECK=1`.

## session_guard.py — SessionStart

Reads `style-log.txt`, prints a tally with a few examples, clears the file.
Prints nothing when the log is empty.

This is the other half of the trade in [[What Blocks and What Logs]]: register
faults are not blocked at the time, so they are handed back once, later, where
they cost one short block and nothing gets rewritten.

## tool_directive.py — UserPromptSubmit

Prints one standing line, then anything your words specifically triggered.

```
ultrathink is available: type it to request deeper reasoning on a turn.
Nothing else is preloaded.
```

The trigger table maps a regex over your prompt to a tool worth reaching for:
WebSearch when you ask for a current fact, `/code-review` before a merge,
`/context` for a token question, graphify for an architecture question. On a
turn that matches nothing it prints the one line.

The design rule: a static list becomes wallpaper. Only a line that appears
when its condition is met stays readable. Add your own at the bottom of
`TRIGGERS`, and keep them narrow.

Kill switch: `CLAUDE_NO_DIRECTIVE=1`.

## are_you_sure.py — PreToolUse, optional

See [[Destructive Command Gate]]. Off unless you install with `--with-guard`.

---

Related: [[Checks]], [[Configure]], [[Install]]
