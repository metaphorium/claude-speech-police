# Claude Speech Police

[![tests](https://github.com/YOUR-USERNAME/claude-speech-police/actions/workflows/tests.yml/badge.svg)](https://github.com/YOUR-USERNAME/claude-speech-police/actions/workflows/tests.yml)
[![license: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)
[![no dependencies](https://img.shields.io/badge/dependencies-none-brightgreen.svg)](install.py)

**Claude tells you it verified something. It didn't. You find out an hour later.**

This is four small hooks that make that specific failure expensive for Claude
and cheap for you. No framework, no agent swarm, no daemon. Four Python files
and two markdown files, all under 50 KB, all readable in one sitting.

```
Before                                    After
─────────────────────────────────────     ─────────────────────────────────────
"All set! I've verified the config        《告。》 Config updated. The check:
 and everything works end to end."
                                          $ python check.py
                                          3 hooks registered, 3 resolve, exit 0

"That should be about 200 lines."         《Unverified.》 Roughly 200 lines.
                                          I have not counted this turn.

"I've fixed the parser — it's much        《告。》 Parser fixed. 12/12 tests
 more robust now."                        pass; the two that failed before
                                          are the malformed-input cases.
```

The middle column is not a prompt asking nicely. It is a `Stop` hook that reads
the finished reply, checks it against rules on disk, and **blocks the turn** if
a claim has no evidence behind it. Claude rewrites before you ever see it.

---

## What it actually catches

Two kinds of fault, treated differently on purpose.

**Blocked and rewritten** — anything that changes what the reply *claims*:

| Fault | Example that gets blocked |
|---|---|
| A number from nowhere | "The file is 7325 bytes" when nothing this turn measured it |
| Assertion without evidence | Three paragraphs of claims, no command, no path, no URL |
| A completion word with no proof | A bare `Done.` |
| An opinion dressed as a finding | A guess with no `《Unverified.》` or `《Inferred.》` mark |
| Retry loops | A third attempt at the same failing thing |

**Recorded, not blocked** — anything that only changes how it *reads*: padding,
flattery, hedges, dead metaphors, scare-quotes, rhetorical closers. These go to
a log, and you get one tally at the start of your next session:

```
SPEECH POLICE — last session
  7 style faults recorded: Padding x3, Hedge x2, Metaphor x1, Deference x1
    e.g. Padding: "Good catch". Cut it. Preamble is not information.
```

That split is the whole design. A blocked reply costs you a visible second
draft, so only a fault that changes the *facts* is worth that cost. Tone gets
counted quietly instead.

---

## Install

Needs Python 3.8+ and Claude Code. Takes about a minute.

```bash
git clone https://github.com/YOUR-USERNAME/claude-speech-police
cd claude-speech-police
python install.py
```

Forked it? `python scripts/set_owner.py your-username` rewrites the URLs and
adds the remote.

That copies four hooks into your Claude config directory, registers three hook
events, and then verifies every file by hash and every registration by reading
the settings back. It merges into existing settings; it never overwrites them.

```
ok  8dcdf53e  speech_police.py
ok  6a2bd952  session_guard.py
ok  d074c89b  tool_directive.py
census rows: 10
ok  registered  Stop -> speech_police.py
ok  registered  SessionStart -> session_guard.py
ok  registered  UserPromptSubmit -> tool_directive.py

verified: everything landed
```

Restart Claude Code. That's it.

| Command | What it does |
|---|---|
| `python install.py` | install and verify |
| `python install.py --verify` | check an existing install, change nothing |
| `python install.py --with-guard` | also arm the destructive-command gate |
| `python install.py --uninstall` | remove it, leave your rules in place |
| `python tests/run_tests.py` | run all 60 checks against the repo |

Windows users can run `.\install.ps1` instead if they prefer PowerShell.
There is no `curl | bash`. You can read every line before it touches anything.

---

## Which plans this works on

**All of them, at no extra cost.** Pro, Max 5x, Max 20x, Team, and API keys.

Hooks run as local subprocesses on your own machine. They are not model calls.
The gate reads a finished reply and exits 0 or 2 — no tokens, no API request,
no network.

| Plan | Works | Extra token cost |
|---|---|---|
| Pro | yes | none for the checks |
| Max 5x | yes | none for the checks |
| Max 20x | yes | none for the checks |
| Team / Enterprise | yes | none for the checks |
| API key | yes | none for the checks |

The one real cost: when a reply *is* blocked, Claude writes a second draft, and
both drafts sit in your transcript. That is roughly one extra reply's worth of
output tokens per block. Style faults were moved out of the blocking path
precisely to keep that rare.

A per-turn hook also injects one line (about 110 bytes) into each message.
The static tool-list version of that file used to cost 2.3 KB per turn and was
read past for an entire session, which is why it now says almost nothing until
your own words trigger something.

---

## The markers

Every reply opens with one of ten marks that names what the reply *is*. This is
the part people either love or delete on day one, and deleting it is fine — the
evidence checks work either way.

| Marker | It means |
|---|---|
| 《告。》 | A statement. Checked, with the check shown. |
| 《Correction.》 | Names an error, mine or yours |
| 《Failure.》 | The step did not work |
| 《Warning.》 | A hazard, with its fix |
| 《Proposal.》 | A forward move, with the control named |
| 《Denied.》 | A refusal, with a clean option |
| 《Unverified.》 | A claim nothing checked |
| 《Inferred.》 | A judgement or read, no check behind it |
| 《Next,》 | The next step in a running sequence |
| 《了。》 | Final acceptance. Terminal. |

The value is not decoration. `《告。》` carries an evidence duty that
`《Unverified.》` does not, so the gate can hold a *checked* claim to a standard
without punishing an honest guess. Say "I think X" and it is a hedge; open with
`《Inferred.》` and it is a marked opinion, and the gate leaves it alone.

Edit `rules/markers.md` to rename them, cut them, or write your own. The table
is read from disk on every check, so a change takes effect on the next reply.

**Not into CJK brackets?** Replace the whole table with `[FACT]`, `[GUESS]`,
`[FAIL]`. Nothing in the code cares what the strings are.

---

## Configure it

Everything lives in two files you can edit.

**`rules/markers.md`** — the marker table, the laws, the retry rule, the
confidence bands. Read fresh on every check.

**`rules/speech-profile.md`** — the full ruleset in prose. Loaded by Claude at
session start, so it shapes the reply as well as judging it.

Common edits:

```bash
# Stop it blocking on unsourced paragraphs (keep the figure check)
# → in hooks/speech_police.py, raise the threshold:
if len(unsourced) >= 3:      # try 5, or delete the block

# Add your own banned phrase
# → in hooks/speech_police.py, PADDING:
r"\bcircle back\b|"

# Turn the whole thing off for one session
export CLAUDE_NO_SPEECH_CHECK=1
```

Every check has an escape hatch, and every escape hatch is one line.

---

## Optional: the destructive-command gate

`--with-guard` arms a second hook on `PreToolUse`. Before Claude runs anything
that deletes, force-overwrites, or rewrites git history, it stops and asks:

```
Are you sure.

This does recursive delete, and nothing here undoes it.

Before re-issuing, answer in the reply:
  - What exactly is at the target? List it, do not assume.
  - Does a copy exist elsewhere? Name the path, or say none.
  - Did the user ask for THIS path, or one you inferred?
```

Claude answers the three questions and re-issues. Scratch and temp paths are
exempt, so ordinary work is untouched. It fails **closed**: if the hook cannot
read its input, it blocks rather than waving the command through.

Off by default, because it will interrupt you.

---

## Works with Obsidian

`docs/` is a working Obsidian vault. Open that folder in Obsidian and you get
the whole ruleset as a linked graph — every marker, every check, every escape
hatch, cross-linked with `[[wikilinks]]`.

```
Obsidian → Open folder as vault → claude-speech-police/docs
```

Point your own vault at the rules instead, if you'd rather keep one vault:

```bash
# macOS / Linux
ln -s "$PWD/rules" ~/vaults/my-vault/claude-rules
# Windows
mklink /J "%USERPROFILE%\vaults\my-vault\claude-rules" "%CD%\rules"
```

Claude edits the rules, Obsidian shows you the diff in your graph, and the gate
picks up the change on the next reply. No sync step.

---

## Works with graphify

If you use [graphify](https://github.com/anthropics/skills) to turn folders into
knowledge graphs, this repo is built to be one:

```bash
/graphify . --obsidian
```

Every rule file cross-references the hook that enforces it, so the graph comes
out as a real dependency map rather than a word cloud. Ask questions of it:

```bash
/graphify query "which checks block and which only log?"
/graphify query "what happens when the census file is missing?"
```

The `graphify` trigger in `tool_directive.py` fires on architecture questions,
so Claude reaches for the graph instead of re-reading files one at a time.

---

## What this is not

Being straight with you, since that is the whole point of the project:

- **Not a jailbreak or a system-prompt hack.** It reads finished replies and
  supplies rules. Claude's own guidelines are untouched.
- **Not a multi-agent framework.** There is no orchestrator, no swarm, no
  "agentic OS". Four hooks and two markdown files.
- **Not magic.** It catches what a regex can catch. An invented metaphor, a
  subtly wrong conclusion, a confident misreading of your code — those still
  get through. It catches unbacked *claims*, which is a narrower thing and the
  most common one.
- **Not free of friction.** Blocked replies double in your transcript. That is
  the cost of the mechanism and it is visible on purpose.
- **Not a personality.** Delete the markers, keep the evidence checks. Delete
  the evidence checks, keep the markers. Both halves stand alone.

---

## Why hooks and not a skill or a CLAUDE.md rule

A rule in `CLAUDE.md` is advice. It sits in context and competes with
everything else there, and on a long session it loses.

A hook is a subprocess with an exit code. `speech_police.py` returns 2 and the
turn does not ship. It does not matter how the conversation has drifted, how
long the session has run, or how convincing the reply looked while being
written. The check runs the same on message 400 as on message 4.

That is the entire argument for this repo: **enforcement beats instruction**,
and the enforcement should cost nothing to run.

---

## How it works

```
you type something
  │
  ├─ UserPromptSubmit → tool_directive.py   one line, plus anything your
  │                                          words specifically triggered
  ├─ (Claude works, calls tools)
  │
  ├─ PreToolUse → are_you_sure.py           optional; stops destructive
  │                                          commands to ask three questions
  └─ Stop → speech_police.py                reads the finished reply
             │
             ├─ claim faults  → exit 2, rewrite before you see it
             └─ style faults  → append to style-log.txt

next session
  └─ SessionStart → session_guard.py        prints last session's tally, clears
```

`speech_police.py` gets the whole turn, not just the reply: your message, every
tool result, and the final text. That is how the figure check works. A number
in the reply must appear in something the turn actually produced.

---

## Contributing

Issues and PRs welcome. Two asks:

1. **New checks come with test cases.** `tests/run_tests.py` is one file with a
   `case(name, fn, expected_exit)` helper. Add yours next to the others.
2. **A check that fires on ordinary prose is a bug.** Nine of the original
   patterns were removed for exactly that — they banned grammar rather than
   rhetoric. If yours fires on a sentence a careful writer would use, it needs
   narrowing before it ships.

---

## Licence

MIT. Do what you like with it.
