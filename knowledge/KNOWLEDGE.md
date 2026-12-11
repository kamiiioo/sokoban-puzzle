# Knowledge Base — Sokoban Project
Read this before working. Wrong entries are logged in `TRAPS.md`.

## 1. Source documents
- `Project 1 Part 1.pdf` — model (SokobanPuzzle, Node), BFS, Pygame interface.
- `Project 1 Part 2.pdf` — **supersedes Part 1**: adds `f`, `setF()`, A*, heuristics h1, h2, and asks
  for a 3rd heuristic h3 + a comparison on the 5 test levels of Figure 4.

## 2. Rules (from the brief)
- One player, 4 moves: UP (-1,0), DOWN (1,0), LEFT (0,-1), RIGHT (0,1). Step cost c = 1.
- Player moves into a free cell, or pushes one box into a free cell behind it. No pulling, no double push.
- #boxes == #targets. Win = all boxes on targets, any order.

## 3. Symbols
| Char | Meaning | | Char | Meaning |
|---|---|---|---|---|
| `R` | player | | `B` | box |
| `O` | wall | | `.` | player on target |
| ` ` | empty | | `*` | box on target |
| `S` | target | | | |

## 4. Design decisions
- 2026-12-05: Coordinates are `(row, col)` so the move vectors match the brief exactly.
- 2026-12-05: A state = `(player, frozenset(boxes))`. Walls/targets live in a shared `Level` object,
  so successors are cheap and hashing/equality use only the dynamic part.
- 2026-12-05: "Number of steps taken by an algorithm" = **nodes expanded**. Also shown: nodes generated,
  solution cost (= number of moves = g of goal node), time.
- 2026-12-05: BFS follows the course pseudocode (goal test when a child is generated; explored set +
  frontier set). A* does the goal test when a node is popped (needed for optimality).
- 2026-12-05: Python is 3.15 → use **pygame-ce** (`import pygame` works the same). See TRAP-001.

## 5. Heuristics
- **h1** = boxes not on a target. Admissible (each needs ≥ 1 push).
- **h2** = 2·h1 + Σ_box min_target Manhattan. **Not admissible** (a box 1 push away scores 3),
  so A*-h2 can return a non-optimal solution; it usually expands fewer nodes.
- **h3 (ours)** = dead-square detection + minimum-cost box↔target assignment + player approach:
  - if any box is on a *dead square* (a cell from which no push sequence can ever reach a target,
    computed once per level by "pulling" from each target) → h = ∞ (prune the node);
  - otherwise h = min over one-to-one assignments of Σ Manhattan(box, target)  (no two boxes share a target)
    + max(0, Manhattan(player, nearest misplaced box) − 1).
  - Admissible: every box needs ≥ its Manhattan distance in pushes, targets are distinct, and the player
    must walk to a box before the first push. Dead-square boxes can never be solved. So A*-h3 stays optimal.

## 6. Levels
The 5 levels in `sokoban/levels.py` were transcribed from Figure 4 by pixel-grid measurement
(Exemple 2 has the target under the player: `.`; Exemple 4 starts with one box already on a target: `*`).

## 7. Benchmark results
2026-12-05, `python benchmark.py`. Cost = moves, Steps = nodes expanded.

| Level | BFS cost / steps | A* h1 | A* h2 | A* h3 (ours) |
|---|---|---|---|---|
| Exemple 1 | 4 / 11 | 4 / 11 | 4 / 8 | 4 / 5 |
| Exemple 2 | 29 / 1079 | 29 / 1079 | 29 / 679 | 29 / 229 |
| Exemple 3 | 33 / 2496 | 33 / 2428 | 33 / 1360 | 33 / 337 |
| Exemple 4 | 30 / 6051 | 30 / 4918 | 30 / 2664 | 30 / 955 |
| Exemple 5 | 25 / 8446 | 25 / 6421 | 25 / 1569 | 25 / 836 |

Conclusions: all algorithms find the same (optimal) cost on these levels. h1 barely beats BFS (it is
almost flat). h2 halves the work but is not admissible (optimality not guaranteed in general).
h3 expands 4–10× fewer nodes than BFS while staying admissible → best heuristic.

## 8. Look & feel
- 2026-12-11: Cute pastel theme in `sokoban/game.py`: pink polka-dot background, mint checker floor,
  lilac "jelly" walls, caramel boxes with faces (they turn pink with happy eyes on a target),
  pink heart targets, a round kitty as the player. Fonts: Comic Sans MS (falls back to Segoe UI).
- Buttons: colour groups (blue = solve, mint = compare, peach = level, pink = undo/reset). On hover the
  colour fades to a brighter shade, the text turns white, the button lifts 2 px and the cursor becomes a hand.
  A button fires on mouse release and looks pressed (darker) while held.
- All colours are constants at the top of `game.py`; change them there only.
