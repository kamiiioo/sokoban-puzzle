"""Search-tree node."""
from __future__ import annotations


class Node:
    __slots__ = ("state", "parent", "action", "g", "f")

    def __init__(self, state, parent=None, action=None, g=0, f=0):
        self.state = state      # SokobanPuzzle
        self.parent = parent    # Node or None
        self.action = action    # action that produced this node from parent
        self.g = g              # path cost (step cost c = 1)
        self.f = f              # fitness used by A*

    def child(self, action, state):
        return Node(state, self, action, self.g + 1)

    def setF(self, heuristic):
        """f = g + h(state)."""
        self.f = self.g + heuristic(self.state)
        return self.f

    def getPath(self):
        """States from the initial state to this one."""
        path, node = [], self
        while node is not None:
            path.append(node.state)
            node = node.parent
        return path[::-1]

    def getSolution(self):
        """Actions applied to the initial state to reach this one."""
        actions, node = [], self
        while node.parent is not None:
            actions.append(node.action)
            node = node.parent
        return actions[::-1]

    def __lt__(self, other):
        return self.f < other.f
