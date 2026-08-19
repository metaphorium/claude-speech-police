#!/usr/bin/env python3
"""Claude Speech Police — installer. Works on Windows, macOS and Linux.

    python install.py              install, then verify
    python install.py --verify     check an existing install, change nothing
    python install.py --uninstall  remove the hooks and the settings entries
    python install.py --with-guard also register the destructive-command gate

Copies four hooks and two rule files into your Claude config directory and
registers three hook events in settings.json. Existing settings are merged,
never replaced: anything already registered stays registered.

Every landed file is verified by hash afterwards, because a copy call returning
success is not evidence that the bytes arrived.
"""

import argparse
import hashlib
import json
import os
import pathlib
import shutil
import subprocess
import sys

REPO = pathlib.Path(__file__).resolve().parent
HOME = pathlib.Path(os.environ.get("CLAUDE_CONFIG_DIR")
                    or pathlib.Path.home() / ".claude")
SETTINGS = HOME / "settings.json"

HOOKS = ["speech_police.py", "session_guard.py", "tool_directive.py",
         "are_you_sure.py"]
RULES = ["markers.md", "speech-profile.md"]

# (event, matcher, script). A matcher of None means the event takes none.
CORE = [
    ("Stop", None, "speech_police.py"),
    ("SessionStart", None, "session_guard.py"),
    ("UserPromptSubmit", None, "tool_directive.py"),
]
OPTIONAL = [("PreToolUse", "Bash|PowerShell", "are_you_sure.py")]


def sha(path):
    return hashlib.sha256(pathlib.Path(path).read_bytes()).hexdigest()


def read_settings():
    if SETTINGS.exists():
        raw = SETTINGS.read_text(encoding="utf-8").strip()
        if raw:
            try:
                return json.loads(raw)
            except ValueError:
                sys.exit(f"{SETTINGS} is not valid JSON. Fix or move it, then "
                         f"run this again.")
    return {}


def write_settings(data):
    SETTINGS.parent.mkdir(parents=True, exist_ok=True)
    SETTINGS.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")


def command_for(script):
    return f'python "{(HOME / "hooks" / script).as_posix()}"'


def install_files():
    (HOME / "hooks").mkdir(parents=True, exist_ok=True)
    (HOME / "rules").mkdir(parents=True, exist_ok=True)
    for h in HOOKS:
        shutil.copy2(REPO / "hooks" / h, HOME / "hooks" / h)
    for r in RULES:
        shutil.copy2(REPO / "rules" / r, HOME / "rules" / r)


def register(regs):
    j = read_settings()
    hooks = j.setdefault("hooks", {})
    for event, matcher, script in regs:
        groups = hooks.setdefault(event, [])
        if any(script in h.get("command", "")
               for g in groups for h in g.get("hooks", [])):
            continue                              # already there, leave it
        group = {"hooks": [{"type": "command",
                            "command": command_for(script),
                            "timeout": 10}]}
        if matcher:
            group["matcher"] = matcher
        groups.append(group)
    write_settings(j)


def unregister():
    j = read_settings()
    for event, groups in (j.get("hooks") or {}).items():
        j["hooks"][event] = [
            g for g in groups
            if not any(any(name in h.get("command", "") for name in HOOKS)
                       for h in g.get("hooks", []))]
    write_settings(j)


def verify(regs):
    fail = 0
    for sub, names in (("hooks", HOOKS), ("rules", RULES)):
        for n in names:
            src, dst = REPO / sub / n, HOME / sub / n
            if not dst.exists():
                print(f"MISSING   {dst}")
                fail += 1
                continue
            if sha(src) != sha(dst):
                print(f"MISMATCH  {dst}")
                fail += 1
            else:
                print(f"ok  {sha(dst)[:8]}  {n}")

    # The gate is the point of the install, so prove it can read its census.
    probe = (
        "import importlib.util,sys;"
        f"s=importlib.util.spec_from_file_location('sp', r'{HOME / 'hooks' / 'speech_police.py'}');"
        "m=importlib.util.module_from_spec(s); s.loader.exec_module(m);"
        "c=m.census(); print('census rows:', len(c)); sys.exit(0 if c else 1)")
    if subprocess.run([sys.executable, "-c", probe]).returncode != 0:
        print("CENSUS EMPTY — the gate would block every reply")
        fail += 1

    j = read_settings()
    for event, _matcher, script in regs:
        found = any(script in h.get("command", "")
                    for g in (j.get("hooks") or {}).get(event, [])
                    for h in g.get("hooks", []))
        print(("ok  registered  " if found else "NOT REGISTERED  ")
              + f"{event} -> {script}")
        if not found:
            fail += 1

    if fail:
        print(f"\nFAILED: {fail} problem(s)")
        return 1
    print("\nverified: everything landed")
    return 0


def main():
    ap = argparse.ArgumentParser(description="Install Claude Speech Police.")
    ap.add_argument("--verify", action="store_true", help="check, change nothing")
    ap.add_argument("--uninstall", action="store_true", help="remove it")
    ap.add_argument("--with-guard", action="store_true",
                    help="also register the destructive-command gate")
    a = ap.parse_args()

    regs = CORE + (OPTIONAL if a.with_guard else [])

    if a.uninstall:
        unregister()
        for h in HOOKS:
            (HOME / "hooks" / h).unlink(missing_ok=True)
        print("uninstalled: hooks removed, settings entries dropped, "
              "rules left in place")
        return 0

    if not a.verify:
        install_files()
        register(regs)
    rc = verify(regs)
    if rc == 0:
        print("\nRestart Claude Code, or open a new session, for the hooks "
              "to load.")
    return rc


if __name__ == "__main__":
    raise SystemExit(main())
