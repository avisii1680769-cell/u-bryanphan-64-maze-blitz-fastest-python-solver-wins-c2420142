# Validation

The differential and stress suite passed on both Python 3.12.3 and Python 3.13.18. The kit's Docker driver is unavailable in this VM, so its `process` driver was used; that driver is unisolated and does not reproduce the server's container timing.

## Kit grader

`node ../u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142-kit/cli/makefun.mjs grade-local --kit ../u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142-kit --bot . --driver process --worktree --json`

Passed all three public examples: 3/3, score 100/100. The grader ran two executions and its L1 regrade reproduced the result. Example results: `ex1-brief` 34/34, `ex2-edges` 33/33, and `p1-practice` 33/33. The kit grader reported no per-example timing in process mode; the wall times below come from separate file-I/O runs of the entrypoint, including interpreter startup. The process driver found local Python 3.13.18.

| Public example | Result | Python 3.12.3 | Python 3.13.18 |
| --- | --- | ---: | ---: |
| `ex1-brief` | Pass | 0.029916 s | 0.026545 s |
| `ex2-edges` | Pass | 0.030071 s | 0.020037 s |
| `p1-practice` | Pass | 0.061059 s | 0.055368 s |

## Differential correctness

`python3 tests/verify.py` checked 521 generated mazes against an independent textbook BFS using `(row, column)` tuples and a deque. It passed 521/521 cases (100%), covering 1,605,352 cells across legal batches. The cases include 2×2 and thin grids, blocked start/exit pockets, diagonal-only contact, disconnected grids, open and dense grids, long serpentine corridors, and braided mazes. Generated inputs are created in memory and are not stored in the repository.

## Maximum-size timing stress

The verifier also ran three legal batches of 64 mazes and 230,400 cells each. Every batch's full answer set matched the independent reference; wall time includes interpreter startup, file reads/writes, and BFS. All runs were below the 0.75-second per-test cap on this machine.

| Batch | Workload | Cells | Python 3.12.3 | Python 3.13.18 |
| --- | --- | ---: | ---: | ---: |
| 1 | Braided 120×120 maze plus random mixed-density mazes | 230,400 | 0.055675 s | 0.068101 s |
| 2 | Long serpentine corridors | 230,400 | 0.075787 s | 0.076035 s |
| 3 | Dense random-wall mazes | 230,400 | 0.044253 s | 0.025476 s |

Detailed machine-readable results from the Python 3.13.18 run are in [`tests/results.json`](tests/results.json). These local measurements are not server CPU-time measurements; the server uses its pinned Python 3.13 grading image.
