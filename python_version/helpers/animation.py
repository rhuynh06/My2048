"""Map each original tile to its destination before the random spawn."""

from collections import Counter
from math import sin, pi


def motion(board, action):
    size = len(board)
    paths = []
    for line in range(size):
        cells = [(line, i) if action in ("left", "right") else (i, line)
                 for i in range(size)]
        if action in ("right", "down"):
            cells.reverse()
        pending = None
        index = 0
        for source in cells:
            value = int(board[source])
            if not value:
                continue
            if pending == value:
                pending = None
            else:
                pending = value
                index += 1
            paths.append((source, cells[index - 1], value))
    return paths


def tiles(board, paths, progress):
    if paths and progress < 0.65:
        t = 1 - (1 - progress / 0.65) ** 3
        for (r, c), (y, x), value in paths:
            yield r + (y - r) * t, c + (x - c) * t, value, 1
        return
    counts = Counter(dest for _, dest, _ in paths)
    for row, col in zip(*board.nonzero()):
        scale = 1
        if paths and progress < 1:
            count = counts[row, col]
            if count == 0:
                scale = (progress - 0.65) / 0.35
            elif count == 2:
                scale += 0.14 * sin(pi * (progress - 0.65) / 0.35)
        yield row, col, int(board[row, col]), scale
