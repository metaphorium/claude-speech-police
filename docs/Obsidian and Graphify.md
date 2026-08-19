---
tags: [setup, integration]
---

# Obsidian and Graphify

## This vault

`docs/` is a working Obsidian vault. Open the folder as a vault and the whole
ruleset appears as a linked graph: every rule connects to the check that
enforces it and the hook that runs it.

```
Obsidian → Open folder as vault → claude-speech-police/docs
```

The graph is coloured by tag, so hook notes and rule notes separate visually.

## Keeping one vault

Rather than a second vault, link the rules into your existing one. On macOS or
Linux use `ln -s`; on Windows use a directory junction:

```
ln -s "$PWD/rules" ~/vaults/my-vault/claude-rules
```

Claude edits `markers.md`, Obsidian shows the change in your graph, and the
gate reads it on the next reply. No sync step, because both sides read the same
file.

## Graphify

If you use the graphify skill, this repo is built to be a good graph:

```
/graphify . --obsidian
```

Each rule file names the hook that enforces it, and each hook names the rules
it reads, so the extracted edges are real dependencies rather than shared
vocabulary. Then ask it questions:

```
/graphify query "which checks block and which only log?"
/graphify query "what happens when the census file is missing?"
/graphify query "how does a figure get exempted?"
```

The `graphify` trigger in [[Hooks|tool_directive.py]] fires on architecture
questions, so Claude reaches for the graph instead of re-reading files one at a
time.

## Why the docs are written this way

Short notes, heavy cross-linking, one idea per file. That shape suits Obsidian's
graph and graphify's extraction, and it is easier to read than one long page.

---

Related: [[Start Here]], [[Configure]]
