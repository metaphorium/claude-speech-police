---
tags: [rule, reference]
---

# Checks

Every check, what it catches, and what it deliberately allows. Blocking checks
first. See [[What Blocks and What Logs]] for why the line is drawn here.

## The figure check

A number or hash in an asserting paragraph must appear in this turn's tool
output or in your own message.

```
The file is 8130 bytes.        passes if 8130 was printed this turn
The file was 7325 bytes.       blocks if nothing produced 7325
The stale one was `7325`.      passes: backticks name it rather than claim it
That 7325 reading is stale.    passes: an honest flag
《Unverified.》 It was 7325.     passes: the marker carries the doubt
Established 2026-08-16.        passes: hyphens exclude dates and ranges
Node v24.18.0 runs it.         passes: dots exclude version strings
```

Honest flags that clear a figure: `unverified`, `unchecked`, `stale`, `from
memory`, `out of date`, `give or take`, `roughly`, `approximately`, `ballpark`.

## The sourcing check

Three or more asserting paragraphs over 120 characters with no source and no
honest flag blocks. Two is ordinary prose.

What counts as a source: a URL, a file path, a command that ran, a figure this
turn produced, a fenced block immediately below, or a sentence naming where the
claim came from — the log, the run, the check, what it returned.

## The marker checks

A reply needs a marker from [[The Markers|the census]]. Exceptions:

- Four words or fewer asserting nothing needs none. `Yes.` `No.` `Not yet.`
- A completion word or a figure leaves that floor. `Done.` blocks.
- A marker inside backticks is a mention, not a use.

A reattempt past 2 blocks. See [[The Markers#The failure rule]].

## The invitation rule

`《Unverified.》` and `《Inferred.》` are exempt from sourcing, so they need a
reason to be reachable. The gate reads *your* turn for an invitation: a
question mark, an opinion cue (`what do you think`, `recommend`, `your take`,
`estimate`), or a statement that nothing reliable exists.

Without one, those markers block and the reply is expected to verify instead.

## The confidence rules

Under `《Inferred.》`, a speculative phrase must carry a number:

```
It might tie to the restore cost.          blocks: no number
It might tie to the restore cost, 50%.     passes: a long shot is 40-60%
Far-fetched, 10%: the drive letter did.    blocks: below 40 with no sources
Per the two files read, 20%: it did.       passes: the chain is named
Refactoring the hook would help, 55%.      blocks: weights are research only
```

Code and design are verified and reported under `《告。》`, or not claimed. A
percentage on a build decision is a guess wearing a measurement's clothes.

## Recorded, never blocking

Rhetorical closers, padding, hedges, deference, metaphors, scare-quotes,
self-as-actor framing, and three em-dash glosses in one paragraph.

Each has exemptions worth knowing:

```
It logged "say the word" last night.    a quoted phrase is a mention
```
```
That is the point.
```
```
in one line of the loop                 a size, not a closer
That is the whole file, 8130 bytes.     a statement of extent
matches a full stop at the end          the punctuation mark by name
I should have the output shortly.       future perfect, not self-critique
Per the log it seems it fired twice.    inference marking with its evidence
The link is not a copy, but a pointer.  ordinary contrast
```

Nine patterns were removed during development for firing on ordinary prose.
A check that fires on a sentence a careful writer would use is a bug — see
CONTRIBUTING.

---

Related: [[The Markers]], [[Configure]], [[Hooks]]
