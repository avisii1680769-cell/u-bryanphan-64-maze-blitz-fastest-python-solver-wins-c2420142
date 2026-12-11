#!/usr/bin/env python3
"""Exact, file-based shortest-path solver for batches of small mazes."""

from __future__ import annotations

import os


WALL = 35  # ord('#')


def _distance(grid: bytearray, width: int, start: int, end: int) -> int:
    """BFS over a wall-padded flat grid; mutate grid to mark discovered cells."""
    grid[start] = WALL
    frontier = [start]
    next_frontier: list[int] = []
    depth = 0

    while frontier:
        for cell in frontier:
            up = cell - width
            if grid[up] != WALL:
                if up == end:
                    return depth + 1
                grid[up] = WALL
                next_frontier.append(up)

            down = cell + width
            if grid[down] != WALL:
                if down == end:
                    return depth + 1
                grid[down] = WALL
                next_frontier.append(down)

            left = cell - 1
            if grid[left] != WALL:
                if left == end:
                    return depth + 1
                grid[left] = WALL
                next_frontier.append(left)

            right = cell + 1
            if grid[right] != WALL:
                if right == end:
                    return depth + 1
                grid[right] = WALL
                next_frontier.append(right)

        frontier, next_frontier = next_frontier, []
        depth += 1

    return -1


def solve(data: bytes) -> bytes:
    """Parse one input batch and return its newline-terminated answers."""
    tokens = data.split()
    if not tokens:
        return b""

    token_index = 0
    count = int(tokens[token_index])
    token_index += 1
    answers: list[str] = []

    for _ in range(count):
        rows = int(tokens[token_index])
        cols = int(tokens[token_index + 1])
        token_index += 2

        width = cols + 2
        stride = rows + 2
        grid = bytearray(b"#") * (stride * width)
        start = end = -1

        for row_index in range(rows):
            row = tokens[token_index]
            token_index += 1
            offset = (row_index + 1) * width + 1
            grid[offset:offset + cols] = row
            start_column = row.find(b"S")
            if start_column >= 0:
                start = offset + start_column
            end_column = row.find(b"E")
            if end_column >= 0:
                end = offset + end_column

        answers.append(str(_distance(grid, width, start, end)))

    return ("\n".join(answers) + "\n").encode()


def main() -> None:
    input_dir = os.environ.get("MAKEFUN_INPUT_DIR", "/input")
    output_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    input_name = next(name for name in os.listdir(input_dir) if name.endswith(".in"))
    with open(os.path.join(input_dir, input_name), "rb") as source:
        result = solve(source.read())
    output_name = input_name[:-3] + ".out"
    with open(os.path.join(output_dir, output_name), "wb") as target:
        target.write(result)


if __name__ == "__main__":
    main()
