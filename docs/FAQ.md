---
tags: [reference]
---

# FAQ

**Does this cost tokens?**
Not to run. Hooks are local subprocesses, not model calls. A *blocked* reply is
written twice, which costs one extra reply's worth of output. See
[[Plans and Cost]].

**Does it work on Pro?**
Yes, and on Max 5x, Max 20x, Team, and API keys. Nothing here is plan-gated.

**Will it slow Claude down?**
The gate runs in well under a second on a normal reply. Measured worst case on
a 1 MB reply: under a second. Ten thousand transcript records: about a tenth of
a second.

**Does it change Claude's system prompt or bypass its guidelines?**
No. It reads finished replies and supplies rules in files you control. Claude's
own guidelines are untouched.

**Why do some replies appear twice?**
Because a `Stop` hook fires *after* the reply is emitted. It can force a
rewrite; it cannot retract what was already shown. Both drafts stay visible.
That is why only claim faults block — see [[What Blocks and What Logs]].

**Can it be tricked?**
Yes. A quoted phrase is treated as a mention rather than a use, so quoting a
banned phrase is allowed by design. If you wanted to defeat the checks you
could. It is a guard rail, not a sandbox.

**What does it miss?**
A regex cannot judge whether a conclusion is right. A confident misreading of
your code, an invented metaphor, a wrong inference from correct data — all
pass. It catches unbacked *claims*, which is narrower and more common.

**Do I have to use the markers?**
No. Delete the table and keep the evidence checks, or keep the markers and
delete the checks. Both halves stand alone. See [[Configure]].

**It fired on a sentence that was fine. Is that a bug?**
Yes, and worth reporting. Nine patterns were cut during development for banning
grammar rather than rhetoric. A check that fires on ordinary prose gets
narrowed or removed.

**The optional gate stopped a command that only mentioned a dangerous word.**
Known limitation. It matches patterns in the command text, so a script that
merely contains the word `rmdir` in a here-document can trip it. Answer its
three questions and re-issue, or leave it disarmed.

**Does it work with other agents or models?**
The hook contract is Claude Code's. The rules are plain markdown and would
transfer, but nothing here has been tested elsewhere.

**How do I remove it?**
`python install.py --uninstall`. Hooks and settings entries go, your rules stay.

---

Related: [[Start Here]], [[Checks]], [[Plans and Cost]]
