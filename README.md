# 64-Maze Blitz: Fastest Python Solver Wins

[![make.fun · u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142](https://make.fun/badge/u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142.svg)](https://make.fun/bounty/u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142)
[![rank](https://make.fun/badge/u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142/KanekiCraynet/u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142/rank.svg)](https://make.fun/bounty/u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142)
[![reward](https://make.fun/badge/u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142/KanekiCraynet/u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142/reward.svg)](https://make.fun/bounty/u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142)

Bounty: https://make.fun/bounty/u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142

A Python 3.13 program (`main.py`, standard library only) that solves a batch
of 2D grid mazes: minimum 4-directional steps from `S` to `E`, or `-1` if
unreachable. Built for the make.fun bounty
`u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142`.

## Contract

- Reads the single input from `/input/<id>.in`, writes one line per maze to
  `/output/<id>.out`. Standard input is closed and standard output is not
  read during grading (stdin/stdout are only a fallback for the sample check
  in the listing).
- Input: line 1 is `T` (1..64); each maze is `R C` (2..120) followed by `R`
  lines of `C` characters (`.`, `#`, `S`, `E`). Exactly one `S` and one `E`
  per maze, on different cells.
- Output: one integer per maze, LF-terminated, nothing else.
- Each hidden test holds at most 250,000 cells and has a 0.75 s wall-time
  cap, Python startup included.

## How it works

- **Whole-grid bit-parallel BFS.** The grid is one Python `int`: bit
  `r*(C+1)+c`, with one guard (wall) bit at each row end so `<<1`/`>>1`
  never leak across rows. One BFS level is a handful of big-int ops on the
  whole grid at once, not one op per row.
- **Bidirectional.** Both frontiers expand in strict alternation; the first
  overlap is the shortest distance.
- **SWAR mask build.** The walkable mask is built from the raw input bytes
  with zero-byte detection plus a staged bit-gather (no per-cell Python
  loop), so parsing a 250k-cell test costs well under a millisecond.
- **Flat-BFS fallback.** If bidirectional BFS needs more than 2000 levels
  (long snake mazes, where bit-parallel BFS is O(distance x rows)), it bails
  to a flat BFS over a wall-padded grid, which is O(cells) and always inside
  the cap.

## Benchmark (local, Python 3.12.3, this VM; grader runs Python 3.13)

- Public examples: ex1-brief, ex2-edges, p1-practice — all pass.
- p1-practice (40 mazes, ~212,000 cells): ~21 ms.
- 64 open 120x120 mazes (921,600 cells, beyond the hidden-test cap):
  ~86 ms. 8 snake 120x120 mazes (distance 7,259): ~78 ms.
- Cross-checked against a plain flat BFS on 500 random mazes: identical
  answers.
