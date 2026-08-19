#!/usr/bin/env python3
"""Run every check against the hooks in this repo, not against an install.

    python tests/run_tests.py           run all, print a tally
    python tests/run_tests.py -v        print every case

Each case drives speech_police.py exactly the way Claude Code does: a JSON
event on stdin, a transcript file on disk. Exit 0 means the reply would pass,
2 means it would be blocked and rewritten.
"""

import json
import os
import pathlib
import subprocess
import sys
import tempfile

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

ROOT = pathlib.Path(__file__).resolve().parent.parent
GATE = ROOT / "hooks" / "speech_police.py"
GUARD = ROOT / "hooks" / "are_you_sure.py"
VERBOSE = "-v" in sys.argv

M = lambda s: "《" + s + "》 "          # 《marker》 + space
G, UNV, INF = M("告。"), M("Unverified."), M("Inferred.")
TICK, DQ, EM = chr(96), chr(34), "—"

U = lambda t: {"message": {"role": "user", "content": [{"type": "text", "text": t}]}}
TR = lambda t: {"message": {"role": "user", "content": [{"type": "tool_result", "content": t}]}}
A = lambda t: {"message": {"role": "assistant", "content": [{"type": "text", "text": t}]}}

# The gate skips logging for transcripts under a temp directory so fixtures do
# not fill the boot report. This suite tests the log, so it opts back in.
os.environ["CLAUDE_SPEECH_LOG_ALWAYS"] = "1"
LOG = pathlib.Path(os.environ.get("CLAUDE_CONFIG_DIR")
                   or pathlib.Path.home() / ".claude") / "style-log.txt"


def gate(records):
    d = tempfile.mkdtemp()
    f = pathlib.Path(d) / "t.jsonl"
    f.write_text("\n".join(json.dumps(r) for r in records), encoding="utf-8")
    r = subprocess.run(
        [sys.executable, str(GATE)],
        input=json.dumps({"hook_event_name": "Stop",
                          "transcript_path": str(f),
                          "stop_hook_active": False}),
        capture_output=True, text=True, encoding="utf-8")
    return r.returncode, [l[2:] for l in (r.stderr or "").splitlines()
                          if l.startswith("- ")]


def guard(payload):
    r = subprocess.run([sys.executable, str(GUARD)], input=payload,
                       capture_output=True, text=True, encoding="utf-8")
    return r.returncode, []


CASES = []


def case(name, fn, want):
    CASES.append((name, fn, want))


OUT = [U("go"), TR("size 8130   files: 26   exit 0")]
ASK = [U("what do you think?"), TR("size 8130   files: 26   exit 0")]
ASKN = [U("what do you think?"), TR("nothing")]
NONE = [U("go"), TR("nothing")]
PAD = (" This sentence carries the paragraph past the length threshold so the "
       "sourcing rule considers it without naming any evidence at all.")
D = [f"The gate blocks {EM} a rewrite follows.",
     f"The hook fires {EM} the reply doubles.",
     f"The census loads {EM} rows arrive."]
RI = "Remove" + "-Item"

# ---- the census -----------------------------------------------------------
for k in ["告。", "Correction.", "Failure.", "Warning.", "Proposal.",
          "Denied.", "Unverified.", "Inferred.", "Next,", "了。"]:
    case(f"census keeps {k}",
         lambda k=k: gate((ASK if k in ("Unverified.", "Inferred.") else OUT)
                          + [A(M(k) + "The suite returned zero.")]), 0)
case("invented marker blocks",
     lambda: gate(OUT + [A(M("Verified.") + "It ran.")]), 2)
case("a marker named in backticks is not used",
     lambda: gate(OUT + [A(G + "We cut " + TICK + "《Report.》" + TICK
                          + " from the census.")]), 0)

# ---- the floor ------------------------------------------------------------
case("floor: Yes.", lambda: gate(OUT + [A("Yes.")]), 0)
case("floor: No.", lambda: gate(OUT + [A("No.")]), 0)
case("floor: Done. is a claim", lambda: gate(OUT + [A("Done.")]), 2)
case("floor: a bare figure is a claim", lambda: gate(OUT + [A("18 rows.")]), 2)
case("no marker on a real reply",
     lambda: gate(OUT + [A("Plain text with no marker here.")]), 2)
case("a bare marker is enough", lambda: gate(OUT + [A(M("了。"))]), 0)

# ---- the failure rule -----------------------------------------------------
case("Failure. plain",
     lambda: gate(OUT + [A(M("Failure.") + "The command returned non-zero.")]), 0)
case("Reattempting, 1",
     lambda: gate(OUT + [A(M("Failure. Reattempting, 1") + "The file tool instead.")]), 0)
case("Reattempting, 2",
     lambda: gate(OUT + [A(M("Failure. Reattempting, 2") + "A different path.")]), 0)
case("Reattempting, 3 exceeds the cap",
     lambda: gate(OUT + [A(M("Failure. Reattempting, 3") + "Again.")]), 2)

# ---- sourcing -------------------------------------------------------------
p = lambda c: G + c + PAD
case("1 unsourced paragraph", lambda: gate(NONE + [A(p("The sweep behaved."))]), 0)
case("2 unsourced paragraphs",
     lambda: gate(NONE + [A(p("The sweep behaved.") + "\n\n" + p("The corpus was broad."))]), 0)
case("3 unsourced paragraphs",
     lambda: gate(NONE + [A(p("The sweep behaved.") + "\n\n" + p("The corpus was broad.")
                            + "\n\n" + p("It holds."))]), 2)
case("3 paragraphs, one sourced",
     lambda: gate(NONE + [A(G + "The suite returned zero." + PAD + "\n\n"
                            + p("The corpus was broad.") + "\n\n" + p("It holds."))]), 0)
case("a fenced block sources its paragraph",
     lambda: gate(NONE + [A(G + "The sweep behaved." + PAD + "\n\n```\nexit 0\n```\n\n"
                            + p("The corpus was broad.") + "\n\n" + p("It holds."))]), 0)
case("Unverified. is exempt from sourcing",
     lambda: gate(ASKN + [A(UNV + "The sweep behaved." + PAD + "\n\n" + UNV
                            + "The corpus was broad." + PAD + "\n\n" + UNV + "It holds." + PAD)]), 0)
case("Inferred. is exempt from sourcing",
     lambda: gate(ASKN + [A(INF + "One folder beats three." + PAD + "\n\n" + INF
                            + "The cost lands on restore." + PAD + "\n\n" + INF + "It holds." + PAD)]), 0)

# ---- figures --------------------------------------------------------------
case("a figure from this turn's output",
     lambda: gate(OUT + [A(G + "The file is 8130 bytes.")]), 0)
case("a figure from nowhere",
     lambda: gate(OUT + [A(G + "The file was 7325 bytes.")]), 2)
case("a figure in backticks is named, not claimed",
     lambda: gate(OUT + [A(G + "The stale one was " + TICK + "7325" + TICK + ".")]), 0)
case("a figure flagged stale",
     lambda: gate(OUT + [A(G + "That 7325 reading is stale.")]), 0)
case("a date is not a measurement",
     lambda: gate(OUT + [A(G + "Established 2026-08-16 and holds.")]), 0)
case("a version string is not a measurement",
     lambda: gate(OUT + [A(G + "Node v24.18.0 runs it.")]), 0)

# ---- doubt markers --------------------------------------------------------
case("Inferred. when asked",
     lambda: gate(ASK + [A(INF + "One folder beats three for restore.")]), 0)
case("Inferred. uninvited",
     lambda: gate(OUT + [A(INF + "One folder beats three for restore.")]), 2)
case("speculation with no confidence",
     lambda: gate(ASK + [A(INF + "The layout might tie to the restore cost.")]), 2)
case("speculation at 50%",
     lambda: gate(ASK + [A(INF + "The layout might tie to the restore cost, 50%.")]), 0)
case("below the floor with no sources",
     lambda: gate(ASK + [A(INF + "Far-fetched, 10%: the drive letter changes it.")]), 2)
case("below the floor, sources named",
     lambda: gate(ASK + [A(INF + "Per the two files read, a long shot: it changes, 20%.")]), 0)
case("a weight on build work",
     lambda: gate(ASK + [A(INF + "Refactoring the hook would help, 55%.")]), 2)

# ---- style: recorded, never blocking --------------------------------------
STYLE = [
    ("rhetorical closer", G + "That is the whole story."),
    ("padding", G + "Good catch on the count."),
    ("hedge", G + "The import probably resolves."),
    ("deference", G + "The update waits, held at your word."),
    ("metaphor", G + "Caching is not a silver bullet here."),
    ("scare-quote", G + "The gate is a " + DQ + "police" + DQ + " layer."),
    ("self-as-actor", G + "A hook runs whether or not I agree."),
    ("three em-dash glosses", G + " ".join(D)),
]
for name, text in STYLE:
    case(f"style is logged, not blocked: {name}",
         lambda t=text: gate(OUT + [A(t)]), 0)

# ---- style exemptions that must not fire ----------------------------------
case("a quoted banned phrase is a mention",
     lambda: gate(OUT + [A(G + "It logged " + DQ + "say the word" + DQ + " last night.")]), 0)
case("code inside a fence is not prose",
     lambda: gate(OUT + [A(G + "Result below.\n\n```\nThat is the point.\n```")]), 0)
case("two glosses are a choice",
     lambda: gate(OUT + [A(G + " ".join(D[:2]))]), 0)
case("it seems, with its evidence named",
     lambda: gate(OUT + [A(G + "Per the log it seems the hook fired twice.")]), 0)

# ---- the destructive-command gate -----------------------------------------
case("guard passes git status",
     lambda: guard(json.dumps({"tool_name": "Bash",
                               "tool_input": {"command": "git status"}})), 0)
case("guard stops a recursive delete",
     lambda: guard(json.dumps({"tool_name": "PowerShell",
                               "tool_input": {"command": RI + " /some/path -Recurse"}})), 2)
case("guard sees through a list-form command",
     lambda: guard(json.dumps({"tool_name": "Bash",
                               "tool_input": {"command": ["rm", "-rf", "/some/path"]}})), 2)
case("guard exempts scratch paths",
     lambda: guard(json.dumps({"tool_name": "PowerShell",
                               "tool_input": {"command": RI + " /tmp/scratchpad/x -Recurse"}})), 0)
case("guard fails closed on junk",
     lambda: guard("not json at all"), 2)
case("guard stays quiet with no input", lambda: guard(""), 0)


def main():
    if LOG.exists():
        LOG.unlink()
    failed = []
    for name, fn, want in CASES:
        rc, notes = fn()
        ok = rc == want
        if not ok:
            failed.append(name)
        if VERBOSE or not ok:
            mark = "ok  " if ok else "FAIL"
            note = f"  {notes[0][:60]}" if notes else ""
            print(f"  {mark} {name:44} exit={rc} want={want}{note}")

    logged = 0
    if LOG.exists():
        logged = len([l for l in LOG.read_text(encoding="utf-8").splitlines() if l.strip()])
        LOG.unlink()

    print(f"\n  {len(CASES) - len(failed)}/{len(CASES)} passing")
    print(f"  {logged} style faults recorded rather than blocked")
    if failed:
        print("  FAILING: " + ", ".join(failed))
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
