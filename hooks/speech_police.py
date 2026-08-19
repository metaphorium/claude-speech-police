#!/usr/bin/env python3
"""Stop hook — inspect the finished reply against the speech profile.

A hook, not an agent: it costs no tokens, spawns nothing, and runs whether or
not the reply's author noticed the rule. Exit 2 blocks the turn and hands the
message back, so the reply is rewritten rather than shipped.

Checks are mechanical and few. Anything requiring judgement is left out — a
gate that fires on taste produces noise, and noise gets ignored.

Set CLAUDE_NO_SPEECH_CHECK=1 to disable for a session.
"""

import json
import os
import re
import sys

if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")

MARKER = re.compile(r"《[^》]{1,40}》")

# The retry form of 《Failure.》: 《Failure. Reattempting, 1》 then 2, no further.
RETRY = re.compile(r"Failure\.\s*Reattempting,\s*(\d+)")
RETRY_MAX = 2

# Sentences whose job is emphasis rather than information.
CLOSERS = re.compile(
    r"\bthat(?:'s| is) the (?:whole|entire) \w+\s*[.!?]*$|"
    r"\bthat(?:'s| is) the point\b|"
    r"\bwhich is the point\b|"
    r"\bthat(?:'s| is) the tell\b|"
    r"\band that changes everything\b|"
    r"\bthat(?:'s| is) what matters\b|"
    r"(?<=[,;] )full stop\s*[.!?]|"
    r"\bthat(?:'s| is) the (?:real|honest|uncomfortable|damning) \w+|"
    r"\b(?:it|that)(?:'s| is) not\b[^.!?]{2,40},\s*(?:it|that)(?:'s| is)\b|"
    r"\bfor the \w+ time (?:tonight|today|this session)\b|"
    r"\bthe honest (?:version|answer|part)\b|"
    r"\bworth (?:naming|saying) plainly\b", re.I)

# Structural padding: preamble, self-congratulation, closing offers.
PADDING = re.compile(
    r"\blet me (?:be clear|explain|walk you through)\b|"
    r"\bto be (?:clear|honest|fair)\b|"
    r"(?:^|(?<=\n)|(?<=[.!?] )|(?<=\u300b )|(?<=- ))here(?:'s| is) (?:what|the thing|why)\b|"
    r"\bthe (?:short|honest|uncomfortable) (?:version|answer)\b|"
    r"\bI (?:should|shouldn't) have \w+(?:ed|en|un|ne|it|ut|ade|old|un)\b|"
    r"\bgood (?:catch|question|point)\b|"
    r"\banything else\b\??$|"
    r"\blet me know if\b|"
    r"\bhappy to\b", re.I)

# A long marked paragraph that asserts with no source and no honest flag is
# the shape of a claim nothing checked.
UNVERIFIED_FLAGS = ("unverified", "not checked", "haven't verified",
                    "i'm guessing", "couldn't verify", "untested", "assuming",
                    "unchecked", "did not test", "no evidence",
                    # Saying a figure is stale IS the honest flag. Without
                    # these, reporting an out-of-date number required either
                    # asserting it or quoting it.
                    "stale", "from memory", "out of date", "outdated",
                    "no longer current", "may have changed", "since changed",
                    # An estimate stated as an estimate is honest. `give or
                    # take` says the figure is approximate, which is what a
                    # source would otherwise have to settle.
                    "give or take", "roughly", "approximately", "ballpark",
                    "order of")
# Stamped onto a paragraph that introduces a fenced block, then read back as a
# source mark. A sentinel rather than a rule, so nothing a reply can type will
# forge it.
SOURCED = "\x00fenced\x00"
SOURCE_MARKS = (SOURCED, "http://", "https://", ".md", ".csv", ".json", ".py",
                ".ps1", ".bat", ".txt", ".jsonl", ".log",
                "ran:", "tested", "grep", "docs", "source:",
                "exit ", "bytes", "=",
                # Widened 2026-08-18. Each of these names where a claim came
                # from, which is what the rule actually asks for.
                "returned", "output", "the log", "the run", "the file",
                "the check", "the test", "the suite", "line ", "sha",
                "matched", "printed", "read back", "listed", "measured")
# `per` as a word, not the tail of `paper` or `upper`.
SOURCE_WORDS = re.compile(r"\b(?:per|via|from)\b", re.I)

# A recommendation, a question or a refusal asserts nothing about the system,
# so there is nothing for it to cite. Only the marks that state a fact carry
# the sourcing duty.
ASSERTING = ("告", "Answer", "Assessment", "Affirmed", "Negative", "Report",
             "Correction", "Confirmed", "Successful", "Failure", "Warning")

# Hedges that soften a claim instead of marking it unverified.
HEDGE = re.compile(
    r"\b(?:probably|presumably|I think|I believe|it seems|arguably|"
    r"sort of|fairly confident|reasonably sure)\b", re.I)

# One sentence shape repeated down a whole reply reads as performance even
# when every clause is plain. Three or more em-dash glosses is the tell.
DASH = re.compile(r"\S\s+—\s+\S")

# Double quotes are reserved for code, the user's exact words, and cited
# research. A short quoted fragment carrying no path, no citation and no
# attribution verb is scare-quoting: emphasis wearing the costume of a source.
SCARE_QUOTE = re.compile(r"[\"“]([^\"“”\n]{1,28})[\"”]")
QUOTE_OK = re.compile(
    r"[\\/.]|^\-|\d|"                       # a path, flag or number
    r"^(?:exit|ran|bytes|sha256|md5)\b|"    # command output
    r"《|》", re.I)
ATTRIBUTION = re.compile(
    r"\b(?:you (?:said|wrote|asked|called)|your words|per|according to|"
    r"docs? (?:say|state)|source:|quoted|reads|literally|verbatim|"
    r"the (?:phrase|term|line|string|word))\b", re.I)

# 《Unverified.》 and 《Inferred.》 are for when the user asks what I think, or
# when no reliable data exists to check against. They are not a way around the
# sourcing rule on ordinary work: the exemption is earned by the question, not
# taken by the marker. This reads the user's own words for the invitation.
INVITED = re.compile(
    r"\?|"                                   # any question
    r"\b(?:opinion|your (?:take|view|read|call|thoughts?|judgement|judgment))\b|"
    r"\b(?:what do you|do you think|would you|should we|should I|recommend|"
    r"prefer|suggest|advise|guess|estimate|assume|imagine|any idea|"
    r"how would|which would|is it worth|thoughts on)\b|"
    r"\b(?:no data|nothing to check|cannot verify|can't verify|unknowable)\b",
    re.I)
INVITED_MARKS = ("Unverified.", "Inferred.")

# A far-fetched link is allowed under 《Inferred.》 — that is what the marker is
# for — but it states how far. Speculation without a number reads with the same
# weight as a finding; a number says plainly it is a guess worth this much.
SPECULATION = re.compile(
    r"\b(?:might (?:tie|connect|relate|explain|be)|may (?:tie|connect|relate|"
    r"explain|be)|could (?:tie|connect|relate|explain|be|indicate)|"
    r"long shot|far.?fetched|tenuous|speculativ\w*|a stretch|"
    r"if .{0,40} then maybe|possibly (?:because|related|the))\b", re.I)
CONFIDENCE = re.compile(r"\b(\d{1,3})\s?%")
LONG_SHOT_FLOOR = 40          # a long shot lives between 40 and 60
# Below the floor the inference chain is shown: which sources were read to
# reach a number that low, named in the same paragraph.
# Weights belong to research. Code and design are verified or not claimed —
# a percentage on a build decision is a guess wearing a measurement's clothes.
BUILD_CONTEXT = re.compile(
    r"\b(?:implement|refactor|build|ship|deploy|the (?:hook|script|gate|patch|"
    r"function|module|regex|check|suite))\b|\.(?:py|ps1|json|bat|jsonl)\b",
    re.I)

# Framing the model as a party with a stance instead of describing the system.
ACTOR = re.compile(
    r"\bwhether or not I (?:agree|want|like)\b|"
    r"\bI can reason my way (?:around|past)\b|"
    r"\bmy relationship to\b|"
    r"\bif I(?:'m| am) being honest\b", re.I)

# A metaphor is a picture of the thing rather than the thing, and it lands
# after the fact is already complete. Fixed idioms are catchable; an improvised
# one is not, so this list covers the stock phrases and the X-is-the-Y frame.
METAPHOR = re.compile(
    r"\bbelt and braces\b|\bbelt and suspenders\b|"
    r"\bmoving the goalposts\b|\bthe tip of the iceberg\b|"
    r"\blow.hanging fruit\b|\bboil the ocean\b|\bmove the needle\b|"
    r"\bcanary in the\b|\bsmoking gun\b|\bsilver bullet\b|"
    r"\bpaper over\b|\bkick the can\b|\bthe elephant in the\b|"
    r"\bthe same coin\b|\btwo sides of\b|\ba house of cards\b|"
    r"\bwearing .{0,20}(?:clothes|costume|hat)\b|"
    r"\bis the (?:belt|trousers|glue|scaffolding|plumbing|skeleton)\b|"
    r"\blike a \w+ (?:with|without|in) a\b", re.I)

# Courtly register: the retainer's idiom. It adds deference to a sentence that
# already carried the fact, which is an adopted voice by another route.
DEFERENCE = re.compile(
    r"\b(?:at|on|per|awaiting) your (?:word|command|order|pleasure|leave|"
    r"discretion|say-so)\b|"
    r"\bas you (?:wish|say|command|prefer)\b|"
    r"\bshall I\b|"
    r"\bif it (?:please|pleases) (?:you|the)\b|"
    r"\bat your (?:service|disposal)\b|"
    r"\byour (?:call|ruling) (?:alone|entirely)\b|"
    r"\bI (?:stand|remain) ready\b|"
    r"\bwith your (?:permission|blessing)\b|"
    r"\bwhenever you (?:are ready|see fit|deem)\b|"
    r"\bthe (?:call|decision|choice|ruling) is yours\b|"
    r"\byours to (?:call|rule|decide)\b", re.I)

# The census is read from disk, never hardcoded. A copied list is a second
# source of truth that drifts silently from the first — the same failure the
# duplicated marker files already represent.
_HOME = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CENSUS_FILES = [
    os.path.join(_HOME, "rules", "markers.md"),
    os.path.join(_HOME, "speech-profile.md"),
    os.path.join(_HOME, "rules", "speech-profile.md"),
]


def census() -> set:
    """Table rows only: a marker named in prose does not join the set."""
    for path in CENSUS_FILES:
        try:
            with open(path, encoding="utf-8", errors="ignore") as fh:
                found = {m.group(1) for line in fh if line.startswith("| 《")
                         for m in [re.search(r"《([^》]+)》", line)] if m}
            if found:
                return found
        except OSError:
            continue
    return set()


# The sacred question, asked mechanically: is this figure verified, or did I
# write it down? A count, a line number, a size or a hash that appears nowhere
# in this turn's tool output and nowhere in the user's message was produced
# from memory. `three entries` in PADDING — actual count 12 — is the shape.
# The hyphen exclusion keeps dates and ranges out: `2026-08-17` is a label,
# not a measurement, and flagging it taught the gate nothing.
FIGURE = re.compile(r"(?<![\w.\-])(\d[\d,]{1,}|[0-9a-f]{6,})(?![\w.\-])")


def turn(path: str):
    """Return (reply, evidence) — the last reply, and everything it may cite.

    Evidence is this turn's tool output plus the user's own words. A record is
    a turn boundary only when it is a user message carrying no tool_result;
    tool results arrive under the user role too, and treating those as the
    boundary would empty the evidence on every multi-call turn.
    """
    recs = []
    try:
        with open(path, encoding="utf-8", errors="ignore") as fh:
            for line in fh:
                line = line.strip()
                if not line:
                    continue
                try:
                    recs.append(json.loads(line))
                except ValueError:
                    continue
    except OSError:
        return "", "", ""

    def blocks(rec):
        msg = rec.get("message") or rec
        c = msg.get("content")
        return c if isinstance(c, list) else ([{"type": "text", "text": c}]
                                              if isinstance(c, str) else [])

    def role(rec):
        return (rec.get("message") or rec).get("role")

    start = 0
    for i, r in enumerate(recs):
        if role(r) == "user" and not any(
                b.get("type") == "tool_result" for b in blocks(r)):
            start = i

    asked = ""
    if start < len(recs):
        asked = " ".join(b.get("text", "") for b in blocks(recs[start])
                         if isinstance(b, dict) and b.get("type") == "text")

    reply, evidence = "", []
    for r in recs[start:]:
        for b in blocks(r):
            if not isinstance(b, dict):
                continue
            if role(r) == "assistant" and b.get("type") == "text":
                reply = b.get("text", "")
            else:
                evidence.append(json.dumps(b.get("content", b.get("text", "")),
                                           ensure_ascii=False))
    return reply, "\n".join(evidence), asked


def last_reply(path: str) -> str:
    try:
        with open(path, encoding="utf-8", errors="ignore") as fh:
            text = ""
            for line in fh:
                line = line.strip()
                if not line:
                    continue
                try:
                    rec = json.loads(line)
                except ValueError:
                    continue
                msg = rec.get("message") or rec
                if msg.get("role") != "assistant":
                    continue
                content = msg.get("content")
                if isinstance(content, str):
                    text = content
                elif isinstance(content, list):
                    text = "\n".join(b.get("text", "") for b in content
                                     if isinstance(b, dict) and b.get("type") == "text")
            return text
    except OSError:
        return ""


# `it seems` next to named evidence is inference-marking, which the profile
# asks for: a claim read off a log is honestly reported as read, not asserted.
# The same word with nothing beside it is still softening.
INFERENCE = re.compile(r"\bit seems\b", re.I)


def exempt_hedge(label, hit, text) -> bool:
    if label != "Hedge" or not INFERENCE.fullmatch(hit.group(0).strip()):
        return False
    # A window rather than a sentence: a path like speech_police.py contains a
    # full stop, so splitting on punctuation cuts the evidence off the clause
    # that carries it.
    window = text[max(0, hit.start() - 120): hit.end() + 120]
    return bool(SOURCE_WORDS.search(window)
                or any(m in window.lower() for m in SOURCE_MARKS))


# Style faults are recorded rather than blocked, so the reply is not rewritten
# and the transcript is not doubled. session_guard.py reads this at the next
# session start, reports the tally, and clears it.
# The log lives in the config directory, not beside this file, so that a copy
# run from a clone and a copy installed under ~/.claude write to the same place
# and session_guard.py finds it either way.
STYLE_LOG = os.path.join(os.environ.get("CLAUDE_CONFIG_DIR")
                         or os.path.join(os.path.expanduser("~"), ".claude"),
                         "style-log.txt")
STYLE_LOG_CAP = 200                   # lines; oldest dropped past this


def log_advisory(items) -> None:
    """Append style faults. A logging failure must never block a reply."""
    try:
        lines = []
        if os.path.exists(STYLE_LOG):
            with open(STYLE_LOG, encoding="utf-8", errors="ignore") as fh:
                lines = fh.read().splitlines()
        lines.extend(" ".join(i.split()) for i in items)
        with open(STYLE_LOG, "w", encoding="utf-8") as fh:
            fh.write("\n".join(lines[-STYLE_LOG_CAP:]) + "\n")
    except OSError:
        pass


def main() -> int:
    if os.environ.get("CLAUDE_NO_SPEECH_CHECK") == "1":
        return 0
    try:
        event = json.load(sys.stdin)
    except Exception:
        return 0
    if not isinstance(event, dict):
        return 0                      # a list or scalar payload is not an event
    if event.get("stop_hook_active"):
        return 0                      # never loop

    text, evidence, asked = turn(event.get("transcript_path", ""))
    if not text.strip():
        text = last_reply(event.get("transcript_path", ""))
    if not text.strip():
        return 0

    # A paragraph that introduces a fenced block is sourced by it — the fence
    # holds the command output. Stamping the marker before the strip keeps the
    # evidence visible to the sourcing check without letting code text reach
    # the style patterns.
    text = re.sub(r"\n\n(?=```)", f" {SOURCED}\n\n", text.replace(SOURCED, ""))
    prose = re.sub(r"```.*?```", "", text, flags=re.S)

    # Naming a banned phrase is not using it. Strip anything inside quotes,
    # backticks or a blockquote before the style patterns run — otherwise the
    # only way to report a violation is to commit one.
    scan = re.sub(r"`[^`]*`", " ", prose)
    scan = re.sub(r"[\"“”][^\"“”\n]{0,120}[\"“”]", " ", scan)
    scan = re.sub(r"^\s*>.*$", " ", scan, flags=re.M)
    # Italics and bold mark a named phrase the same way quotes do.
    scan = re.sub(r"(\*{1,3}|_{1,3})(?!\s)([^*_\n]{1,120}?)(?<!\s)\1", " ", scan)

    # Two lists, because a blocked reply costs a visible second draft. A fault
    # that changes what the reply CLAIMS is worth that cost. A fault that only
    # changes how it reads is not: it goes to the log, and session_guard.py
    # reports the tally at the next boot.
    problems = []                     # blocking: correctness of the claim
    advisory = []                     # logged: register and ornament

    known = census()
    if not known:
        # A check that cannot run must say so. Passing everything silently is
        # worse than no gate, because it reads as scrutiny.
        sys.stderr.write("SPEECH CHECK WIRING BROKEN\n\nNo marker census "
                         "found on disk. Say so before relying on this gate.\n")
        return 2

    # The profile says silence gets silence and a one-word message gets a
    # one-word answer; the marker rule said every reply opens with a marker.
    # Both hold if the floor is exempt: a reply of a few words that asserts
    # nothing is the answer itself, and has no act to name. A completion word
    # or a figure is a claim, so it leaves the exemption and needs its marker
    # and its evidence like anything else.
    words = prose.split()
    CLAIM = ("done", "fixed", "verified", "passing", "passed", "working",
             "works", "ready", "complete", "completed", "wired", "created",
             "moved", "deleted", "installed", "committed", "pushed", "clean")
    minimal = (len(words) <= 4
               and not any(w.strip(".,;:!?").lower() in CLAIM for w in words)
               and not FIGURE.search(prose))

    if minimal and not MARKER.search(prose):
        pass                          # the floor: an answer with nothing to name
    elif not MARKER.search(prose):
        problems.append("No marker. Every distinct act opens with one from "
                        "the census.")
    else:
        # Naming a retired marker is not using it. Same rule as the style
        # patterns and the figure check: inside backticks or quotes it is the
        # subject of the sentence, not the act opening it.
        named = re.sub(r"`[^`]*`", " ", prose)
        named = re.sub(r"[\"“”][^\"“”\n]{0,120}[\"“”]", " ", named)
        # Law 7: a marker opens an act. One sitting mid-sentence is a reference
        # to a marker, not a use of it, so only those at the start of a
        # paragraph or line count — otherwise writing about the census is
        # indistinguishable from invoking it.
        opening = re.compile(r"(?:^|\n)\s*(《[^》]{1,40}》)")
        used = {m.strip("《》") for m in opening.findall(named)}
        # 《Failure. Reattempting, n》 is the retry form of 《Failure.》, counted
        # rather than free: two reattempts, each a different permutation, then
        # the result is reported plainly whichever way it went.
        over = sorted(mt.group(1) for u in used
                      for mt in [RETRY.fullmatch(u)]
                      if mt and int(mt.group(1)) > RETRY_MAX)
        stray = {RETRY.sub("Failure.", u) for u in used} - known
        if stray:
            problems.append("Marker not in the census: " +
                            ", ".join(f"《{s}》" for s in sorted(stray)) +
                            ". Use the nearest existing one; never invent.")
        if over:
            problems.append(f"Reattempt {over[0]} exceeds the limit of "
                            f"{RETRY_MAX}. Stop retrying and report the "
                            f"failure flat with 《告。》.")
        # The exemption is earned by the question, not taken by the marker.
        # Speculation under 《Inferred.》 states its confidence as a number.
        for p in prose.split("\n\n"):
            mk = re.match(r"\s*(《[^》]{1,40}》)", p)
            if not (mk and "Inferred." in mk.group(1)):
                continue
            hit = CONFIDENCE.search(p)
            if SPECULATION.search(p) and not hit:
                problems.append(
                    "Speculative link under 《Inferred.》 with no confidence "
                    "given. A long shot is 40% to 60%; say where it sits.")
                break
            if hit and BUILD_CONTEXT.search(p):
                problems.append(
                    f"Confidence figure on build work: {hit.group(0)}. Weights "
                    f"belong to research. Code and design are verified and "
                    f"reported under 《告。》, or not claimed.")
                break
            if hit and int(hit.group(1)) < LONG_SHOT_FLOOR:
                sourced = (SOURCE_WORDS.search(p)
                           or any(s in p.lower() for s in SOURCE_MARKS))
                if not sourced:
                    problems.append(
                        f"{hit.group(0)} is below the long-shot floor of "
                        f"{LONG_SHOT_FLOOR}%. Cite what you read to reach a "
                        f"number that low, in the same paragraph.")
                    break

        uninvited = sorted(u for u in used if u in INVITED_MARKS)
        if uninvited and asked and not INVITED.search(asked):
            problems.append(
                f"《{uninvited[0]}》 used without being asked. Those two are for "
                f"when the user asks what you think, or when nothing reliable "
                f"exists to check against. On ordinary work, verify it and "
                f"report under 《告。》.")

    paras = [p.strip() for p in prose.split("\n\n") if p.strip()]
    paras = [p for p in paras
             if not p.lstrip().startswith(("|", "-", "*", "#", ">", "```"))]
    unsourced = [p for p in paras
                 if (m := MARKER.search(p))
                 and any(a in m.group(0) for a in ASSERTING)
                 and len(p) > 120
                 and not any(s in p.lower() for s in SOURCE_MARKS)
                 and not SOURCE_WORDS.search(p)
                 # A figure that appears in this turn's tool output IS the
                 # source. Reporting a count the check itself printed should
                 # not be treated as an unbacked assertion.
                 and not any(f.group(1).replace(",", "") in evidence
                             for f in FIGURE.finditer(p))
                 and not any(f in p.lower() for f in UNVERIFIED_FLAGS)]
    # Loosened 2026-08-18: two unsourced paragraphs is ordinary prose, three is
    # a pattern. The check exists to catch a reply built entirely on assertion,
    # not to tax a sentence of context beside the evidence.
    if len(unsourced) >= 3:
        problems.append(f"{len(unsourced)} paragraphs assert with no source "
                        f"and no unverified flag. Add the command, path or "
                        f"URL, or say the claim is unchecked in that sentence.")

    if evidence:
        loose = []
        for p in paras:
            mk = MARKER.search(p)
            if not (mk and any(a in mk.group(0) for a in ASSERTING)):
                continue
            if any(f in p.lower() for f in UNVERIFIED_FLAGS):
                continue
            # Naming a figure is not claiming it. A number inside backticks or
            # quotes is being pointed at — usually to say it was wrong — and
            # the only way to report a bad figure must not be to assert it.
            named = re.sub(r"`[^`]*`", " ", p)
            named = re.sub(r"[\"“”][^\"“”\n]{0,120}[\"“”]", " ", named)
            for f in {m.group(1) for m in FIGURE.finditer(named)}:
                bare = f.replace(",", "")
                if bare in evidence or f in evidence:
                    continue
                loose.append(f)
        if loose:
            problems.append(f"ARE YOU SURE. Figure not in this turn's output: "
                            f"{', '.join(sorted(set(loose))[:6])}. Split it: "
                            f"verified this turn, repeated from earlier, or "
                            f"inferred. Re-run whatever was repeated, or open "
                            f"the paragraph with 《Unverified.》 for an unchecked "
                            f"claim or 《Inferred.》 for a judgement.")

    # Quotes inside a code span are data, not rhetoric. The scare-quote check
    # cannot read `scan` — that strips the very quotes it hunts — so it reads a
    # copy with only the code spans blanked out.
    quoted_ok = re.sub(r"`[^`]*`", " ", prose)
    for m in SCARE_QUOTE.finditer(quoted_ok):
        inner = m.group(1)
        line = quoted_ok[max(0, m.start() - 90):m.end() + 40]
        if QUOTE_OK.search(inner) or ATTRIBUTION.search(line):
            continue
        advisory.append(f'Scare-quote: "{inner}". Double quotes are for code, '
                        f'the user\'s exact words, or cited research.')
        break

    # Granted back 2026-08-18 after the outright ban: the dash is allowed, the
    # tic is not. Three in one paragraph is the tic; below that it is a choice.
    worst = max((len(DASH.findall(p)) for p in scan.split("\n\n")), default=0)
    if worst >= 3:
        advisory.append(f"Em-dash gloss x{worst} in one paragraph. Use a full "
                        f"stop, a comma, a colon or a bracket.")

    for label, pat, fix in (
            ("Rhetorical closer", CLOSERS, "State the fact; drop the emphasis."),
            ("Self-as-actor framing", ACTOR, "Describe the system, not your stance."),
            ("Deference", DEFERENCE, "Courtly register is an adopted voice. State the fact; the decision being yours needs no ornament."),
            ("Metaphor", METAPHOR, "No metaphors unless asked. Name the mechanism instead of picturing it."),
            ("Padding", PADDING, "Cut it. Preamble and closing offers are not information."),
            ("Hedge", HEDGE, "Say it plainly, or mark the claim unverified.")):
        hit = pat.search(scan)
        if hit and not exempt_hedge(label, hit, scan):
            advisory.append(f"{label}: \"{hit.group(0).strip()}\". {fix}")

    # A test run drives this with a transcript in a temp directory. Logging
    # those would fill the boot report with fixture text, which is how the
    # first run of the split produced 38 faults that nobody said.
    tp = event.get("transcript_path", "").lower()
    real = ("\\temp\\" not in tp and "/temp/" not in tp
            or os.environ.get("CLAUDE_SPEECH_LOG_ALWAYS") == "1")
    if advisory and real:
        log_advisory(advisory)

    if not problems:
        return 0

    sys.stderr.write("SPEECH CHECK FAILED\n\n" +
                     "\n".join(f"- {p}" for p in problems) +
                     "\n\nRewrite and finish again.\n")
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
