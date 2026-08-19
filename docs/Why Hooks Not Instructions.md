---
tags: [rationale]
---

# Why Hooks Not Instructions

A rule written into `CLAUDE.md` is advice. It sits in context alongside your
code, your conversation, and every tool result, and it competes with all of
them for attention. On a short session it usually wins. On a long one it does
not, and the failure is silent: nothing announces that a rule stopped being
followed.

A hook is a subprocess with an exit code.

```
Stop hook returns 0  →  the reply ships
Stop hook returns 2  →  stderr goes back to Claude, the turn is rewritten
```

That is the whole difference. [[Hooks|speech_police.py]] does not persuade.
It reads the finished text, applies the checks in [[Checks]], and returns a
number. Message 400 gets the same treatment as message 4.

## What this buys

**Consistency that does not decay.** The check is identical on every turn
regardless of how the conversation has drifted.

**Zero token cost to run.** A hook is a local Python process. It is not a model
call. See [[Plans and Cost]].

**Rules you can read and change.** They are markdown and regex, not weights.
When a check misfires you can see exactly why and fix it in one line.

## What it cannot buy

A regex cannot tell whether a conclusion is *correct*. It can tell whether a
number appeared in this turn's tool output, whether a paragraph names any
source at all, whether a completion word arrived without evidence beside it.

Those are narrow things. They are also the most common way a session goes
wrong, which is why they are worth catching mechanically.

For the honest limits, see [[FAQ]].

---

Next: [[Install]] · Related: [[What Blocks and What Logs]], [[Checks]]
