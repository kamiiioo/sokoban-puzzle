# Traps — Mistakes We Never Repeat
Append-only log of mistakes. Read this before working.

## Prevention rules (quick list)
- TRAP-001: On Python ≥ 3.14 install `pygame-ce`, never `pygame`.
- TRAP-002: Lay out panel text relative to the element above it, and check a rendered screenshot before calling UI work done.

---

### TRAP-001 — `pip install pygame` fails on Python 3.15
- Date: 2026-12-05
- Found by: coordinator | Made by: coordinator (environment setup)
- Area: env
- What happened: `python -m pip install pygame` failed with "Failed to build 'pygame' when getting
  requirements to build wheel".
- Root cause: classic `pygame` has no prebuilt wheel for Python 3.15; building from source needs SDL dev libs.
- Fix: installed `pygame-ce` (community edition, same `import pygame` API). `requirements.txt` pins `pygame-ce`.
- Prevention rule: On Python ≥ 3.14 install `pygame-ce`, never `pygame`.
- STATUS: FIXED

### TRAP-002 — Status message drawn on top of the results table legend
- Date: 2026-12-05
- Found by: coordinator (screenshot review) | Made by: coordinator (UI code)
- Area: ui
- What happened: the "A* h3: replaying 30 moves" message was drawn at a fixed offset above the help
  text and overlapped the "Cost = moves  Steps = nodes expanded" line once the table was filled.
- Root cause: two panel elements were positioned independently (one from the top, one from the bottom).
- Fix: the message is now drawn just below the table legend (`sokoban/game.py`, `_draw_panel`).
- Prevention rule: Lay out panel text relative to the element above it, and check a rendered screenshot before calling UI work done.
- STATUS: FIXED
