#!/usr/bin/env python3
"""Differential correctness and maximum-size timing checks; no generated mazes are saved."""

from __future__ import annotations

import json
import os
import random
import subprocess
import sys
import tempfile
import time
from collections import deque
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TASK = ROOT.parent
KIT = TASK / "u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142-kit"
sys.path.insert(0, str(ROOT))
import main  # noqa: E402


def textbook(maze: list[bytes]) -> int:
    rows, cols = len(maze), len(maze[0])
    start = end = None
    for r, row in enumerate(maze):
        for c, value in enumerate(row):
            if value == 83:
                start = (r, c)
            elif value == 69:
                end = (r, c)
    queue = deque([(start[0], start[1], 0)])
    seen = {start}
    while queue:
        r, c, distance = queue.popleft()
        if (r, c) == end:
            return distance
        for nr, nc in ((r - 1, c), (r + 1, c), (r, c - 1), (r, c + 1)):
            if 0 <= nr < rows and 0 <= nc < cols and maze[nr][nc] != 35 and (nr, nc) not in seen:
                seen.add((nr, nc))
                queue.append((nr, nc, distance + 1))
    return -1


def replace_cells(rows: int, cols: int, points: dict[tuple[int, int], int], fill: int = 46) -> list[bytes]:
    grid = [[fill] * cols for _ in range(rows)]
    for (r, c), value in points.items():
        grid[r][c] = value
    return [bytes(row) for row in grid]


def random_maze(rng: random.Random, rows: int, cols: int, wall_probability: float) -> list[bytes]:
    grid = [[35 if rng.random() < wall_probability else 46 for _ in range(cols)] for _ in range(rows)]
    sr, sc = rng.randrange(rows), rng.randrange(cols)
    er, ec = rng.randrange(rows), rng.randrange(cols)
    while (sr, sc) == (er, ec):
        er, ec = rng.randrange(rows), rng.randrange(cols)
    grid[sr][sc], grid[er][ec] = 83, 69
    return [bytes(row) for row in grid]


def serpentine(rows: int, cols: int) -> list[bytes]:
    grid = [[35] * cols for _ in range(rows)]
    for r in range(0, rows, 2):
        grid[r] = [46] * cols
        if r + 1 < rows:
            grid[r + 1][cols - 1 if (r // 2) % 2 == 0 else 0] = 46
    start = (0, 0)
    last_row = rows - 1 if (rows - 1) % 2 == 0 else rows - 2
    end = (last_row, cols - 1 if ((last_row // 2) % 2 == 0) else 0)
    grid[start[0]][start[1]] = 83
    grid[end[0]][end[1]] = 69
    return [bytes(row) for row in grid]


def braided(rows: int, cols: int, rng: random.Random) -> list[bytes]:
    """Carve a coarse randomized DFS maze, then open a few extra braid links."""
    h, w = (rows - 1) // 2, (cols - 1) // 2
    grid = [[35] * cols for _ in range(rows)]
    seen = {(0, 0)}
    stack = [(0, 0)]
    grid[1][1] = 46
    while stack:
        r, c = stack[-1]
        choices = [(nr, nc) for nr, nc in ((r - 1, c), (r + 1, c), (r, c - 1), (r, c + 1))
                   if 0 <= nr < h and 0 <= nc < w and (nr, nc) not in seen]
        if not choices:
            stack.pop()
            continue
        nr, nc = rng.choice(choices)
        seen.add((nr, nc))
        grid[2 * nr + 1][2 * nc + 1] = 46
        grid[r + nr + 1][c + nc + 1] = 46
        stack.append((nr, nc))
    for _ in range(max(1, h * w // 18)):
        r, c = rng.randrange(rows), rng.randrange(cols)
        if grid[r][c] == 35 and ((r % 2 == 1 and c % 2 == 0) or (r % 2 == 0 and c % 2 == 1)):
            grid[r][c] = 46
    end_r, end_c = 2 * (h - 1) + 1, 2 * (w - 1) + 1
    grid[1][1], grid[end_r][end_c] = 83, 69
    return [bytes(row) for row in grid]


def serialize(mazes: list[list[bytes]]) -> bytes:
    parts = [str(len(mazes)).encode()]
    for maze in mazes:
        parts.append(f"{len(maze)} {len(maze[0])}".encode())
        parts.extend(maze)
    return b"\n".join(parts) + b"\n"


def partition(cases: list[list[bytes]]) -> list[list[list[bytes]]]:
    batches: list[list[list[bytes]]] = []
    current: list[list[bytes]] = []
    cells = 0
    for maze in cases:
        size = len(maze) * len(maze[0])
        if current and (len(current) == 64 or cells + size > 250_000):
            batches.append(current)
            current, cells = [], 0
        current.append(maze)
        cells += size
    if current:
        batches.append(current)
    return batches


def run_file_program(input_bytes: bytes, case_id: str) -> tuple[bytes, float]:
    with tempfile.TemporaryDirectory(prefix="maze-check-") as temp:
        in_dir = Path(temp) / "input"
        out_dir = Path(temp) / "output"
        in_dir.mkdir()
        out_dir.mkdir()
        (in_dir / f"{case_id}.in").write_bytes(input_bytes)
        env = os.environ.copy()
        env["MAKEFUN_INPUT_DIR"] = str(in_dir)
        env["MAKEFUN_OUTPUT_DIR"] = str(out_dir)
        before = time.perf_counter()
        subprocess.run([sys.executable, str(ROOT / "main.py")], cwd=ROOT, env=env,
                       check=True, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
        elapsed = time.perf_counter() - before
        return (out_dir / f"{case_id}.out").read_bytes(), elapsed


def build_differential_cases() -> list[list[bytes]]:
    rng = random.Random(0x64B117)
    cases: list[list[bytes]] = []
    cases.append([b"SE", b".."])
    cases.append([b"S#", b"#E"])  # diagonal-only contact is unreachable
    cases.append([b"SE", b"##"])
    cases.append([b"S" + b"." * 118 + b"E", b"#" * 120])
    cases.append([b"S."] + [b".."] * 118 + [b"E."])
    cases.append([b"S" + b"." * 118 + b"E"] + [b"." * 120 for _ in range(119)])
    cases.append(serpentine(119, 117))
    boxed_s = [[46] * 9 for _ in range(9)]
    boxed_s[4][4] = 83
    boxed_s[3][4] = boxed_s[5][4] = boxed_s[4][3] = boxed_s[4][5] = 35
    boxed_s[0][0] = 69
    cases.append([bytes(row) for row in boxed_s])
    boxed_e = [[46] * 9 for _ in range(9)]
    boxed_e[4][4] = 69
    boxed_e[3][4] = boxed_e[5][4] = boxed_e[4][3] = boxed_e[4][5] = 35
    boxed_e[0][0] = 83
    cases.append([bytes(row) for row in boxed_e])
    cases.extend((random_maze(rng, 120, 120, 0.48), braided(120, 120, rng)))
    for i in range(510):
        if i % 8 == 0:
            rows, cols = 2, rng.choice((2, 3, 17, 119, 120))
        elif i % 8 == 1:
            rows, cols = rng.choice((2, 3, 117, 119, 120)), 2
        else:
            rows, cols = rng.randint(2, 120), rng.randint(2, 120)
        probability = (0.47 if i % 3 == 0 else 0.28 if i % 3 == 1 else 0.08)
        cases.append(random_maze(rng, rows, cols, probability))
    return cases


def build_speed_batches() -> list[list[list[bytes]]]:
    rng = random.Random(0x250000)
    result: list[list[list[bytes]]] = []
    mixed = [braided(120, 120, rng)]
    mixed.extend(random_maze(rng, 80, 80, p) for p in (0.08, 0.28, 0.44) for _ in range(5))
    mixed.extend(random_maze(rng, 50, 50, 0.25) for _ in range(48))
    result.append(mixed)

    long_paths = [serpentine(120, 120)]
    long_paths.extend(serpentine(80, 80) for _ in range(15))
    long_paths.extend(serpentine(50, 50) for _ in range(48))
    result.append(long_paths)

    dense = [random_maze(rng, 120, 120, 0.47)]
    dense.extend(random_maze(rng, 80, 80, 0.46) for _ in range(15))
    dense.extend(random_maze(rng, 50, 50, 0.43) for _ in range(48))
    result.append(dense)
    return result


def main_test() -> None:
    public = []
    for case_id in ("ex1-brief", "ex2-edges", "p1-practice"):
        source = KIT / "examples" / "input" / f"{case_id}.in"
        expected = KIT / "examples" / "reference" / f"{case_id}.out"
        actual, elapsed = run_file_program(source.read_bytes(), case_id)
        wanted = expected.read_bytes()
        if actual != wanted:
            raise AssertionError(f"public example mismatch: {case_id}")
        public.append({"id": case_id, "passed": True, "wall_seconds": round(elapsed, 6)})

    diff = build_differential_cases()
    diff_count = diff_cells = 0
    for batch in partition(diff):
        got = main.solve(serialize(batch)).splitlines()
        want = [str(textbook(maze)).encode() for maze in batch]
        if got != want:
            mismatch = next(i for i, (a, b) in enumerate(zip(got, want)) if a != b)
            raise AssertionError(f"differential mismatch at batch item {mismatch}: {got[mismatch]} != {want[mismatch]}")
        diff_count += len(batch)
        diff_cells += sum(len(m) * len(m[0]) for m in batch)

    speed = []
    for index, batch in enumerate(build_speed_batches(), 1):
        cells = sum(len(maze) * len(maze[0]) for maze in batch)
        if len(batch) > 64 or cells > 250_000:
            raise AssertionError(f"speed batch exceeds limits: {len(batch)} mazes, {cells} cells")
        output, elapsed = run_file_program(serialize(batch), f"stress-{index}")
        expected = b"\n".join(str(textbook(maze)).encode() for maze in batch) + b"\n"
        if output != expected:
            raise AssertionError(f"speed batch {index}: answers differ from the independent reference")
        speed.append({"batch": index, "mazes": len(batch), "cells": cells,
                      "wall_seconds": round(elapsed, 6), "within_0_75s": elapsed < 0.75})
        if elapsed >= 0.75:
            raise AssertionError(f"speed batch {index} exceeded 0.75 seconds: {elapsed:.3f}s")

    results = {
        "format": "maze-solver-validation/v1",
        "python": sys.version.split()[0],
        "differential": {"cases": diff_count, "cells": diff_cells, "passed": diff_count,
                         "failed": 0, "pass_rate": 1.0, "reference": "independent tuple-coordinate BFS"},
        "public_examples": public,
        "speed_stress": speed,
    }
    (ROOT / "tests" / "results.json").write_text(json.dumps(results, indent=2) + "\n")
    print(json.dumps(results, indent=2))


if __name__ == "__main__":
    main_test()
