# Contributing

Two rules, both learned the hard way.

## 1. A new check comes with test cases

`tests/run_tests.py` is one file. Add yours next to the others:

```python
case("a figure from nowhere",
     lambda: gate(OUT + [A(G + "The file was 7325 bytes.")]), 2)
```

`case(name, fn, expected_exit)` where 0 means the reply passes and 2 means it
is blocked. Run the suite before opening a PR:

```
python tests/run_tests.py
```

Include a case for what the check **allows**, not only what it catches. Every
false positive found during development was found that way.

## 2. A check that fires on ordinary prose is a bug

Nine patterns were cut for this. They banned grammar rather than rhetoric:

| Removed | Why |
|---|---|
| `not X, but Y` | ordinary contrast |
| `the whole thing` | ordinary noun phrase |
| `same pattern as` | ordinary comparison |
| `you're right that ... and` | conceding an error is required, not padding |
| `kind of` | collides with "this kind of failure" |
| `what this means is` | the causal link the Explaining rule asks for |
| `in one line/sentence/word` | a statement of size, not a closer |
| `more or less` | an honest approximation of a measurement |
| `say the word` | judged not to be padding in practice |

Before proposing a pattern, write three sentences a careful writer would
actually use that contain it. If any of them should pass, narrow the pattern.

## Style of the code

- Comments explain **why**, not what. The what is readable.
- Every check has an escape hatch and it is one line.
- Hooks never raise. A crash in a `Stop` hook is a soft error that silently
  skips the check, which is worse than no check at all.
- No dependencies. Standard library only, Python 3.8+.

## Things that would help

- Test coverage for shells and platforms other than Windows and Git Bash
- A pattern set for a language other than English
- A check for a claim shape not currently caught, with cases proving it does
  not fire on ordinary prose

## Things that would not

- A dependency
- A daemon, a server, or a background process
- An LLM call inside a hook. The whole argument is that this costs nothing to
  run; a model call in the loop throws that away.
