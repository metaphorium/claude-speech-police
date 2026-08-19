---
tags: [overview]
---

# Start Here

This vault documents [[Claude Speech Police]] — four hooks that make Claude
show its evidence, and count the times it doesn't.

Open the graph view. Every rule links to the hook that enforces it, so you can
see at a glance which rules are mechanical and which are on trust.

## The five-minute path

1. [[Why Hooks Not Instructions]] — the argument for the whole thing
2. [[Install]] — one command, verified by hash
3. [[What Blocks and What Logs]] — the split that keeps your transcript clean
4. [[The Markers]] — the ten marks, and how to replace them
5. [[Configure]] — every escape hatch

## The reference

- [[Hooks]] — what each of the four files does
- [[Checks]] — every check, what it catches, what it deliberately allows
- [[Plans and Cost]] — Pro, Max 5x, Max 20x, and what it actually costs
- [[Obsidian and Graphify]] — using this vault, and querying the repo as a graph
- [[FAQ]] — including the honest limits

## The one-paragraph version

Claude sometimes reports work it did not do. Not from malice — a summary
sentence is cheap to generate and expensive to check, so "verified" arrives
before verification does. A `Stop` hook reads the finished reply, looks for
claims with nothing behind them, and returns exit 2 so the turn is rewritten
before you see it. Rules live in markdown you can edit. Nothing calls the API.

See [[Checks]] for exactly what it catches, and [[FAQ]] for what it misses.
