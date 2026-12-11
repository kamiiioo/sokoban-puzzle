"""Compare BFS and A* (h1, h2, h3) on the 5 test levels."""
from sokoban.levels import LEVELS
from sokoban.puzzle import SokobanPuzzle
from sokoban.search import ALGORITHMS


def main():
    header = f"{'Level':<10} {'Algorithm':<8} {'Cost':>5} {'Expanded':>9} {'Generated':>10} {'Time (s)':>9}"
    print(header)
    print("-" * len(header))
    for name, grid in LEVELS.items():
        start = SokobanPuzzle(grid)
        for algo, run in ALGORITHMS.items():
            r = run(start)
            cost = r.cost if r.solved else "-"
            print(f"{name:<10} {algo:<8} {cost!s:>5} {r.expanded:>9} {r.generated:>10} {r.seconds:>9.3f}")
        print()


if __name__ == "__main__":
    main()
