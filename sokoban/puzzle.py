"""Sokoban problem formulation: static Level data + SokobanPuzzle state."""
from __future__ import annotations

WALL, EMPTY, TARGET, BOX, PLAYER = "O", " ", "S", "B", "R"
PLAYER_ON_TARGET, BOX_ON_TARGET = ".", "*"

# Moves in (row, col) exactly as given in the brief.
ACTIONS = {
    "UP": (-1, 0),
    "DOWN": (1, 0),
    "LEFT": (0, -1),
    "RIGHT": (0, 1),
}


class Level:
    """Static part of a board (walls and targets), shared by every state of one puzzle."""

    def __init__(self, walls, targets, height, width):
        self.walls = frozenset(walls)
        self.targets = frozenset(targets)
        self.height = height
        self.width = width
        self._dead = None

    @property
    def dead_squares(self):
        """Cells where a box can never reach any target (computed lazily, once)."""
        if self._dead is None:
            self._dead = self._compute_dead_squares()
        return self._dead

    def _compute_dead_squares(self):
        # A box at cell c can reach a target iff, in reverse, a target can be "pulled" to c.
        # Pulling a box from b to b-d needs b-d and b-2d to be non-wall (player stands at b-2d).
        floor = self.floor_cells()
        alive = set(self.targets)
        stack = list(self.targets)
        while stack:
            b = stack.pop()
            for dr, dc in ACTIONS.values():
                nb = (b[0] - dr, b[1] - dc)
                player = (b[0] - 2 * dr, b[1] - 2 * dc)
                if nb in floor and player in floor and nb not in alive:
                    alive.add(nb)
                    stack.append(nb)
        return frozenset(floor - alive)

    def floor_cells(self):
        return {
            (r, c)
            for r in range(self.height)
            for c in range(self.width)
            if (r, c) not in self.walls
        }


class SokobanPuzzle:
    """One state of the game: the player position and the set of box positions."""

    __slots__ = ("level", "player", "boxes", "_hash")

    def __init__(self, grid=None, *, level=None, player=None, boxes=None):
        """init(): create a state, either from a list of strings (official symbols)
        or, internally, from an existing Level + player + boxes."""
        if grid is not None:
            level, player, boxes = parse_grid(grid)
        self.level = level
        self.player = player
        self.boxes = frozenset(boxes)
        self._hash = hash((self.player, self.boxes))

    # --- required API -------------------------------------------------------------
    def isGoal(self):
        return self.boxes <= self.level.targets

    def successorFunction(self):
        """Return [(action, successor_state), ...] for every legal move."""
        result = []
        for action in ACTIONS:
            nxt = self.move(action)
            if nxt is not None:
                result.append((action, nxt))
        return result

    # --- helpers ------------------------------------------------------------------
    def move(self, action):
        """Apply one action; return the new state, or None if the move is illegal."""
        dr, dc = ACTIONS[action]
        r, c = self.player
        target = (r + dr, c + dc)
        if target in self.level.walls:
            return None
        if target in self.boxes:
            beyond = (r + 2 * dr, c + 2 * dc)
            if beyond in self.level.walls or beyond in self.boxes:
                return None  # cannot push into a wall or push two boxes
            new_boxes = (self.boxes - {target}) | {beyond}
            return SokobanPuzzle(level=self.level, player=target, boxes=new_boxes)
        return SokobanPuzzle(level=self.level, player=target, boxes=self.boxes)

    def boxes_left(self):
        return len(self.boxes - self.level.targets)

    def to_grid(self):
        rows = []
        for r in range(self.level.height):
            row = []
            for c in range(self.level.width):
                p = (r, c)
                on_t = p in self.level.targets
                if p in self.level.walls:
                    ch = WALL
                elif p == self.player:
                    ch = PLAYER_ON_TARGET if on_t else PLAYER
                elif p in self.boxes:
                    ch = BOX_ON_TARGET if on_t else BOX
                else:
                    ch = TARGET if on_t else EMPTY
                row.append(ch)
            rows.append("".join(row).rstrip())
        return rows

    def __str__(self):
        return "\n".join(self.to_grid())

    def __eq__(self, other):
        return (
            isinstance(other, SokobanPuzzle)
            and self.player == other.player
            and self.boxes == other.boxes
        )

    def __hash__(self):
        return self._hash

    def __lt__(self, other):  # tie-breaker safety for heapq
        return self._hash < other._hash


def parse_grid(grid):
    """Parse official symbols into (Level, player, boxes). Validates the board."""
    walls, targets, boxes = set(), set(), set()
    player = None
    height = len(grid)
    width = max(len(row) for row in grid)
    for r, row in enumerate(grid):
        for c, ch in enumerate(row):
            p = (r, c)
            if ch == WALL:
                walls.add(p)
            elif ch == TARGET:
                targets.add(p)
            elif ch == BOX:
                boxes.add(p)
            elif ch == BOX_ON_TARGET:
                boxes.add(p)
                targets.add(p)
            elif ch in (PLAYER, PLAYER_ON_TARGET):
                if player is not None:
                    raise ValueError("level has more than one player")
                player = p
                if ch == PLAYER_ON_TARGET:
                    targets.add(p)
            elif ch != EMPTY:
                raise ValueError(f"unknown symbol {ch!r} at {p}")
    if player is None:
        raise ValueError("level has no player")
    if len(boxes) != len(targets):
        raise ValueError(f"{len(boxes)} boxes but {len(targets)} targets")
    level = Level(walls, targets, height, width)
    _check_enclosed(level, player)
    return level, player, boxes


def _check_enclosed(level, start):
    """The area reachable by the player (ignoring boxes) must not leave the grid."""
    seen, stack = {start}, [start]
    while stack:
        r, c = stack.pop()
        for dr, dc in ACTIONS.values():
            n = (r + dr, c + dc)
            if not (0 <= n[0] < level.height and 0 <= n[1] < level.width):
                raise ValueError("level is not enclosed by walls")
            if n not in level.walls and n not in seen:
                seen.add(n)
                stack.append(n)
