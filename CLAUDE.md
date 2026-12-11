# Sokoban Game Test — Project Rules

Project: USTHB "Problem Solving" Project 1 (Dr. M. SEBAI). The goal is to model the Sokoban puzzle,
solve it with BFS and A* (h1, h2, and our own h3), and show it in a playable Pygame interface.
Part 2 of the brief supersedes Part 1, because it adds A*, `f`, `setF()` and h1/h2/h3.

## How work is done

No sub-agents: the main Claude session writes all the code itself. Two plain files keep the memory:

- `knowledge/KNOWLEDGE.md`: spec facts, design decisions, conventions, benchmark results.
- `knowledge/TRAPS.md`: every mistake, with its cause, the fix and a prevention rule (append-only).

Code layout: `sokoban/puzzle.py` (SokobanPuzzle), `sokoban/node.py` (Node), `sokoban/search.py`
(BFS, A*, h1/h2/h3), `sokoban/levels.py` (Figure 4 levels), `sokoban/game.py` + `main.py` (Pygame),
`benchmark.py`, `tests/`.

## Mandatory loop (every task)

1. **Before working:** read `knowledge/TRAPS.md` and `knowledge/KNOWLEDGE.md`. Never repeat a logged trap.
2. **When a mistake is found** (failed test, wrong spec reading, crash, bad assumption, or a wrong fact
   in KNOWLEDGE.md): append a TRAP entry to `knowledge/TRAPS.md` and add its rule to the quick list. Fix it, then mark the entry FIXED.
3. **When a fact or decision is settled:** record it in `knowledge/KNOWLEDGE.md`.
4. **Done means:** `python -m pytest -q tests` passes, `python benchmark.py` solves all 5 levels,
   and UI changes have been checked on a rendered screenshot.

## Commands

```powershell
python -m pip install -r requirements.txt
python main.py            # play / watch solvers
python benchmark.py       # BFS vs A* table for the 5 test levels
python -m pytest -q tests
```
