---
tags: [design]
---

# What Blocks and What Logs

A blocked reply costs a visible second draft. Both versions sit in your
transcript, which is the real price of enforcement. So the split is drawn on
one question: **does the fault change what the reply claims, or only how it
reads?**

## Blocks the turn

These change the facts, so they are worth a rewrite.

- A figure that appears nowhere in this turn's tool output
- Three or more paragraphs asserting with no source and no honest flag
- A missing or invented [[The Markers|marker]]
- A completion word with no evidence beside it — a bare `Done.`
- `《Unverified.》` or `《Inferred.》` used when nobody asked for an opinion
- A speculative link with no confidence number
- A confidence figure on build work, where weights do not belong
- A figure below 40% with no sources named
- A third reattempt at the same failing step

Full detail in [[Checks]].

## Recorded, never blocks

These change register, not facts. They append one line each to
`style-log.txt`:

- Rhetorical closers
- Padding: preamble, flattery, closing offers
- Hedges
- Deference
- Metaphors
- Scare-quotes
- Self-as-actor framing
- Three em-dash glosses in one paragraph

At the next session start, [[Hooks|session_guard.py]] hands back the tally and
clears the file:

```
SPEECH POLICE — last session
  7 style faults recorded: Padding x3, Hedge x2, Metaphor x1, Deference x1
    e.g. Padding: "Good catch". Cut it. Preamble is not information.
```

## Why not block everything

An earlier version did. Roughly half the blocks were register faults, each
costing a full rewrite of a long reply to fix one word. The transcript filled
with near-identical pairs, and the signal from the blocks that mattered was
buried under the ones that did not.

Moving register out of the blocking path cut the doubling roughly in half
without weakening a single evidence check. Nothing about the rules changed.
Only what happens when one breaks.

---

Related: [[Checks]], [[Configure]], [[Hooks]]
