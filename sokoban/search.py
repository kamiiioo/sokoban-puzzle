"""Search algorithms (BFS, A*) and heuristics h1, h2, h3."""
from __future__ import annotations

import heapq
import itertools
import math
import time
from collections import deque
from dataclasses import dataclass, field

from .node import Node


# ----------------------------------------------------------------------------- heuristics
def manhattan(a, b):
    return abs(a[0] - b[0]) + abs(a[1] - b[1])


def h1(state):
    """Number of boxes not yet on a target."""
    return state.boxes_left()


def h2(state):
    """2 * h1 + sum over boxes of the Manhattan distance to the nearest target."""
    targets = state.level.targets
    return 2 * state.boxes_left() + sum(
        min(manhattan(b, t) for t in targets) for b in state.boxes
    )


def h3(state):
    """Our heuristic (admissible): dead squares -> inf, else minimum-cost one-to-one
    box/target assignment (Manhattan) + distance the player must walk to reach a misplaced box."""
    level = state.level
    dead = level.dead_squares
    if any(b in dead for b in state.boxes):
        return math.inf
    misplaced = [b for b in state.boxes if b not in level.targets]
    if not misplaced:
        return 0
    boxes = list(state.boxes)
    targets = list(level.targets)
    if len(boxes) <= 6:
        best = min(
            sum(manhattan(b, t) for b, t in zip(boxes, perm))
            for perm in itertools.permutations(targets)
        )
    else:  # fall back to a cheaper (still admissible) bound for big levels
        best = sum(min(manhattan(b, t) for t in targets) for b in boxes)
    walk = min(manhattan(state.player, b) for b in misplaced) - 1
    return best + max(0, walk)


HEURISTICS = {"h1": h1, "h2": h2, "h3": h3}


# ----------------------------------------------------------------------------- results
@dataclass
class SearchResult:
    algorithm: str
    node: Node | None            # goal node, or None if no solution
    expanded: int                # "steps" = nodes taken out of the frontier and expanded
    generated: int               # nodes created
    seconds: float
    solution: list = field(default_factory=list)

    @property
    def solved(self):
        return self.node is not None

    @property
    def cost(self):
        return self.node.g if self.node else None


# ----------------------------------------------------------------------------- BFS
def bfs(initial_state, max_expansions=2_000_000):
    """Breadth-first graph search (course pseudocode: goal test on generation)."""
    t0 = time.perf_counter()
    root = Node(initial_state)
    if initial_state.isGoal():
        return SearchResult("BFS", root, 0, 1, time.perf_counter() - t0)
    frontier = deque([root])
    frontier_states = {initial_state}
    explored = set()
    expanded, generated = 0, 1
    while frontier and expanded < max_expansions:
        node = frontier.popleft()
        frontier_states.discard(node.state)
        explored.add(node.state)
        expanded += 1
        for action, succ in node.state.successorFunction():
            if succ in explored or succ in frontier_states:
                continue
            child = node.child(action, succ)
            generated += 1
            if succ.isGoal():
                return _done("BFS", child, expanded, generated, t0)
            frontier.append(child)
            frontier_states.add(succ)
    return _done("BFS", None, expanded, generated, t0)


# ----------------------------------------------------------------------------- A*
def astar(initial_state, heuristic="h3", max_expansions=2_000_000):
    """A* graph search with f = g + h. Goal test when a node is popped."""
    h = HEURISTICS[heuristic] if isinstance(heuristic, str) else heuristic
    name = f"A* ({heuristic if isinstance(heuristic, str) else h.__name__})"
    t0 = time.perf_counter()
    root = Node(initial_state)
    root.setF(h)
    counter = itertools.count()
    open_heap = [(root.f, 0, next(counter), root)]
    best_g = {initial_state: 0}
    closed = set()
    expanded, generated = 0, 1
    while open_heap and expanded < max_expansions:
        f, _, _, node = heapq.heappop(open_heap)
        if node.state in closed:
            continue  # stale duplicate
        if node.state.isGoal():
            return _done(name, node, expanded, generated, t0)
        closed.add(node.state)
        expanded += 1
        for action, succ in node.state.successorFunction():
            if succ in closed:
                continue
            g = node.g + 1
            if g >= best_g.get(succ, math.inf):
                continue
            child = node.child(action, succ)
            if child.setF(h) == math.inf:
                continue  # deadlock: prune
            best_g[succ] = g
            generated += 1
            # tie-break on larger g (deeper first) to reach the goal sooner
            heapq.heappush(open_heap, (child.f, -g, next(counter), child))
    return _done(name, None, expanded, generated, t0)


def _done(name, node, expanded, generated, t0):
    return SearchResult(
        name,
        node,
        expanded,
        generated,
        time.perf_counter() - t0,
        node.getSolution() if node else [],
    )


ALGORITHMS = {
    "BFS": lambda s: bfs(s),
    "A* h1": lambda s: astar(s, "h1"),
    "A* h2": lambda s: astar(s, "h2"),
    "A* h3": lambda s: astar(s, "h3"),
}
