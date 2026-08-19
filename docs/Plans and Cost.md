---
tags: [reference]
---

# Plans and Cost

## Every plan, no extra cost to run

Hooks are local subprocesses. They are not model calls: no tokens, no API
request, no network.

| Plan | Works | Token cost of the checks |
|---|---|---|
| Pro | yes | none |
| Max 5x | yes | none |
| Max 20x | yes | none |
| Team / Enterprise | yes | none |
| API key | yes | none |

The only requirement is Claude Code with hook support and Python 3.8+ on PATH.

## What it does cost

**A blocked reply is written twice.** Both drafts land in your transcript, so a
block costs roughly one extra reply's worth of output tokens. This is why
register faults were moved out of the blocking path — see
[[What Blocks and What Logs]].

**The per-turn hook injects one line.** About 110 bytes on a turn that matches
nothing.

For scale, at the published Opus rate of $5/MTok input, a hundred turns of that
one line costs a fraction of a cent. An earlier version of the same file
printed 2.3 KB per turn and was read past for an entire session, which is why
it now says almost nothing until your own words trigger something.

**The rules load once per session.** `speech-profile.md` is around 15 KB, so
roughly 4k tokens at session start if you import it from `CLAUDE.md`. Cached
across turns. Trim it if that matters to you; nothing breaks.

## Measuring it yourself

```bash
/context
```

That prints the real breakdown. Anything else is an estimate, including the
numbers above.

---

Related: [[Install]], [[Configure]], [[Why Hooks Not Instructions]]
