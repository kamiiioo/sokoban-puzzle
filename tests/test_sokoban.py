"""QA tests."""
import os
import sys

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from sokoban.levels import LEVELS  # noqa: E402
from sokoban.node import Node  # noqa: E402
from sokoban.puzzle import SokobanPuzzle  # noqa: E402
from sokoban.search import ALGORITHMS, astar, bfs, h1, h2, h3  # noqa: E402

SMALL = [
    "OOOOOOO",
    "OR B SO",
    "O     O",
    "OOOOOOO",
]


def test_walk_into_wall_is_illegal():
    s = SokobanPuzzle(SMALL)
    assert s.move("UP") is None
    assert s.move("LEFT") is None


def test_push_box_and_goal():
    s = SokobanPuzzle(SMALL)
    s = s.move("RIGHT").move("RIGHT")  # pushes the box once
    assert s.boxes == {(1, 4)}
    assert not s.isGoal()
    s = s.move("RIGHT")
    assert s.isGoal()
    assert s.move("RIGHT") is None  # box against the wall


def test_cannot_push_two_boxes():
    s = SokobanPuzzle(["OOOOOO", "ORBBSO", "O   SO", "OOOOOO"])
    assert s.move("RIGHT") is None


def test_no_pulling():
    s = SokobanPuzzle(SMALL).move("RIGHT").move("RIGHT")  # player (1,3), box (1,4)
    back = s.move("LEFT")
    assert back.boxes == s.boxes  # box stays


def test_successors_and_symbols_roundtrip():
    for grid in LEVELS.values():
        s = SokobanPuzzle(grid)
        assert [r.rstrip() for r in grid] == s.to_grid()
        for action, succ in s.successorFunction():
            assert s.move(action) == succ


@pytest.mark.parametrize("bad", [
    ["OOOO", "ORBO", "OOOO"],            # box without target
    ["OOOOO", "OR RO", "OBSOO", "OOOO"],  # two players
    ["OOOO", "OBSO", "OOOO"],             # no player
])
def test_invalid_levels_rejected(bad):
    with pytest.raises(ValueError):
        SokobanPuzzle(bad)


def test_node_path_and_solution():
    res = bfs(SokobanPuzzle(SMALL))
    node = res.node
    assert len(node.getSolution()) == node.g == len(node.getPath()) - 1
    assert isinstance(node, Node)


@pytest.mark.parametrize("name", list(LEVELS))
def test_all_algorithms_solve_and_replay(name):
    start = SokobanPuzzle(LEVELS[name])
    results = {a: run(start) for a, run in ALGORITHMS.items()}
    for algo, r in results.items():
        assert r.solved, algo
        s = start
        for action in r.solution:
            s = s.move(action)
            assert s is not None
        assert s.isGoal(), algo
    # BFS is optimal; admissible heuristics (h1, h3) must match it
    assert results["A* h1"].cost == results["BFS"].cost
    assert results["A* h3"].cost == results["BFS"].cost


def test_heuristics_values():
    s = SokobanPuzzle(SMALL)  # box (1,3), target (1,5), player (1,1)
    assert h1(s) == 1
    assert h2(s) == 2 * 1 + 2
    assert h3(s) == 2 + 1  # assignment 2 + walk (2 - 1)
    assert h1(s) == h2(s) - 3


def test_h3_detects_corner_deadlock():
    s = SokobanPuzzle(["OOOOO", "OB  O", "O RSO", "OOOOO"])
    assert h3(s) == float("inf")
    assert not astar(s, "h3").solved


def test_ui_renders_headless():
    os.environ["SDL_VIDEODRIVER"] = "dummy"
    from sokoban.game import SokobanGame

    game = SokobanGame()
    game.draw()
    game.handle_key(__import__("pygame").K_RIGHT)
    game.solve("A* h3")
    for _ in range(500):
        game.update(1.0)
    assert game.state.isGoal()
    game.load_level(4)
    game.compare_all()
    assert len(game.results) == 4
    game.draw()
