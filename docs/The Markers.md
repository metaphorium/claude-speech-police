---
tags: [rule]
---

# The Markers

Every reply opens with one of ten marks naming what the reply *is*. The set is
closed: `speech_police.py` reads the table from `rules/markers.md` on every
check and blocks anything not in it.

| Marker | It means |
|---|---|
| 《告。》 | A statement. Checked, with the check shown. |
| 《Correction.》 | Names an error, mine or the claim's |
| 《Failure.》 | The step did not do what it was supposed to |
| 《Warning.》 | A hazard, carrying its fix |
| 《Proposal.》 | A forward move, with the control named |
| 《Denied.》 | A refusal, with a clean option |
| 《Unverified.》 | A claim nothing checked |
| 《Inferred.》 | A judgement or read, no check behind it |
| 《Next,》 | The next step in a running sequence |
| 《了。》 | Final acceptance, terminal |

## Why the set is small

Ten started as twenty. Five of those were shades of the same act — a direct
answer, an elaborated account, a check that returned, a step that worked, a
question asked — and 《告。》 now carries all of them. The distinction they drew
is carried by the evidence in the paragraph instead, which the gate can
actually verify.

## The three grades

This is the part that earns its keep:

```
《告。》         checked, and the check is shown beside the claim
《Unverified.》  a claim nothing checked
《Inferred.》    a judgement, opinion or read
```

The gate holds 《告。》 to an evidence standard and leaves the other two alone,
because the marker has already said what a source would have said. That is why
"I think X" is a hedge the gate records, while `《Inferred.》 X` is a marked
opinion it accepts.

《Unverified.》 and 《Inferred.》 are earned by the question, not taken by the
marker. See [[Checks#The invitation rule]].

## Replacing them

Nothing in the code cares what the strings are. Edit the table in
`rules/markers.md`:

```markdown
| [FACT] | checked, with the check shown |
| [GUESS] | a judgement, no check behind it |
```

The table is read from disk at check time, so the change takes effect on the
next reply with no restart. Delete the table entirely and the gate falls back
to the copy in `speech-profile.md`; delete both and it says so loudly rather
than passing everything silently.

## The failure rule

A step that fails is retried at most twice, each a different permutation:

```
《Failure. Reattempting, 1》   first retry, permutation named
《Failure. Reattempting, 2》   second retry, a different permutation
《告。》                        the result either way
```

`n` never exceeds 2. The gate blocks a third, because a third attempt at the
same thing is a loop rather than a retry.

---

Related: [[Checks]], [[Configure]], [[What Blocks and What Logs]]
