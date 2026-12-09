"""64-Maze Blitz solver v2: whole-grid bit-parallel bidirectional BFS.

Grid as ONE int: bit r*(C+1)+c, one guard (wall) bit per row end so that
<<1 / >>1 never leak across rows. BFS level = a handful of big-int ops
on the whole grid at once, not one op per row.

Reads /input/<id>.in (single file), writes /output/<id>.out.
Falls back to stdin/stdout when /input holds no .in file (sample check).
Python 3.13 stdlib only. main.py at repo root.
"""

import os
import sys
from collections import deque

# If bidirectional bitset BFS needs more than this many levels (both sides
# summed), bail to flat BFS (better for very long snake mazes).
LEVEL_BUDGET = 2000

_rep_cache = {}


def _rep(byte, n):
    """int with `byte` repeated n times, one per byte position."""
    key = (byte, n)
    v = _rep_cache.get(key)
    if v is None:
        v = byte * (((1 << (8 * n)) - 1) // 255)
        _rep_cache[key] = v
    return v


# Gather masks: one per doubling stage, shared by every maze (fixed width
# 2**17 covers the largest legal grid: 120*121 = 14520 bits, sparse width
# 8*14520 < 2**17). Built lazily, once, by repeated doubling (shift+OR):
# ~0.1 ms for all 14 stages, versus ~7 ms for the chunk*repunit division
# and ~100 ms for building a mask set per grid size.
_GATHER_P = 1 << 17
_gather_masks = []  # stage i: bits=2**(i+1), spacing=2**(i+3)


def _stage_mask(bits, spacing):
    """Keep the low `bits` of every `spacing`-bit group (width _GATHER_P).
    Built by repeated doubling: chunk, then OR in shifted copies."""
    m = (1 << bits) - 1
    shift = spacing
    while shift < _GATHER_P:
        m |= m << shift
        shift *= 2
    return m


def _gather_bits(x, n):
    """x has bits at positions 8*j (j=0..n-1), nothing else set.
    Returns int with bit j = old bit 8*j."""
    bits = 1
    spacing = 8
    i = 0
    while bits < n:
        x |= x >> (spacing - bits)
        bits *= 2
        spacing *= 2
        if i >= len(_gather_masks):
            _gather_masks.append(_stage_mask(bits, spacing))
        x &= _gather_masks[i]
        i += 1
    return x & ((1 << n) - 1)


def build_walk(rows, R, C):
    """rows: list of bytes (len C each). Returns (walk, s_bit, e_bit).
    walk: int, bit r*(C+1)+c = 1 iff cell open. s_bit/e_bit: single-bit ints."""
    n = R * (C + 1)
    blob = b"\x00".join(rows) + b"\x00"
    x = int.from_bytes(blob, "little")
    # wall bytes: '#' (0x23) or guard (0x00)
    y = x ^ _rep(0x23, n)
    one = _rep(0x01, n)
    msb = _rep(0x80, n)
    z_hash = (y - one) & ~y & msb
    z_zero = (x - one) & ~x & msb
    # wall bit0 per byte (from bit7), flipped -> open bit0 per byte.
    # NOTE: do NOT use ~(z)>>7 -- Python arithmetic shift on the
    # negative ~z sign-extends and pollutes low bits.
    openbits = one ^ (((z_hash | z_zero) >> 7) & one)
    walk = _gather_bits(openbits, n)
    js = blob.find(b"S")
    je = blob.find(b"E")
    s_bit = 1 << js
    e_bit = 1 << je
    return walk, s_bit, e_bit


def bfs_bitset(walk, s_bit, e_bit, step):
    """Bidirectional bit-parallel BFS on whole-grid ints.
    Sides strictly alternate (a per-level popcount to pick the smaller
    side cost ~25% of BFS time and bought nothing: total levels is the
    distance either way).
    Each side keeps `avail` = walk & ~visited, maintained incrementally:
    the new frontier is always a subset of avail, so avail ^= frontier
    drops it in one XOR, and each expansion ANDs once against avail
    instead of `& walk & ~visited` (a NOT plus two ANDs per level).
    Returns distance, None if level budget exceeded, -1 if unreachable."""
    fs = s_bit
    fe = e_bit
    vs = s_bit
    ve = e_bit
    avs = walk & ~s_bit
    ave = walk & ~e_bit
    ds = 0
    de = 0
    levels = 0
    while True:
        if fs == 0 or fe == 0:
            return -1
        # expand S side
        ds += 1
        levels += 1
        if levels > LEVEL_BUDGET:
            return None
        f = ((fs << 1) | (fs >> 1) | (fs << step) | (fs >> step)) & avs
        fs = f
        avs ^= f
        vs |= f
        if f & ve:
            return ds + de
        if fs == 0:
            return -1
        # expand E side
        de += 1
        levels += 1
        if levels > LEVEL_BUDGET:
            return None
        f = ((fe << 1) | (fe >> 1) | (fe << step) | (fe >> step)) & ave
        fe = f
        ave ^= f
        ve |= f
        if f & vs:
            return ds + de
        if fe == 0:
            return -1


def bfs_flat(rows, R, C, s, e):
    """Flat BFS over a wall-padded grid. Returns distance or -1."""
    W = C + 2
    pad = b"#" * W
    grid = bytearray(pad)
    for row in rows:
        grid += b"#" + row + b"#"
    grid += pad
    sr, sc = s
    er, ec = e
    start = (sr + 1) * W + (sc + 1)
    goal = (er + 1) * W + (ec + 1)
    if start == goal:
        return 0
    N = len(grid)
    dist = [-1] * N
    dist[start] = 0
    q = [start]
    head = 0
    while head < len(q):
        u = q[head]
        head += 1
        d = dist[u] + 1
        if grid[u - 1] != 35 and dist[u - 1] < 0:
            if u - 1 == goal:
                return d
            dist[u - 1] = d
            q.append(u - 1)
        if grid[u + 1] != 35 and dist[u + 1] < 0:
            if u + 1 == goal:
                return d
            dist[u + 1] = d
            q.append(u + 1)
        if grid[u - W] != 35 and dist[u - W] < 0:
            if u - W == goal:
                return d
            dist[u - W] = d
            q.append(u - W)
        if grid[u + W] != 35 and dist[u + W] < 0:
            if u + W == goal:
                return d
            dist[u + W] = d
            q.append(u + W)
    return -1


def solve_maze(rows, R, C):
    walk, s_bit, e_bit = build_walk(rows, R, C)
    d = bfs_bitset(walk, s_bit, e_bit, C + 1)
    if d is None:
        # Decode S/E positions from the single-bit ints instead of
        # re-scanning every row: bit position = r*(C+1)+c.
        sp = s_bit.bit_length() - 1
        ep = e_bit.bit_length() - 1
        d = bfs_flat(rows, R, C, (sp // (C + 1), sp % (C + 1)),
                     (ep // (C + 1), ep % (C + 1)))
    return d


def solve_all(data):
    toks = data.split()
    if not toks:
        return ""
    t = int(toks[0])
    idx = 1
    out = []
    for _ in range(t):
        R = int(toks[idx])
        C = int(toks[idx + 1])
        idx += 2
        rows = toks[idx:idx + R]
        idx += R
        out.append(str(solve_maze(rows, R, C)))
    return "\n".join(out) + "\n"


def main():
    in_path = None
    out_path = None
    try:
        names = os.listdir("/input")
        for n in names:
            if n.endswith(".in"):
                in_path = "/input/" + n
                out_path = "/output/" + n[:-3] + ".out"
                break
    except OSError:
        pass
    if in_path is not None:
        with open(in_path, "rb") as f:
            data = f.read()
        res = solve_all(data)
        os.makedirs("/output", exist_ok=True)
        with open(out_path, "wb") as f:
            f.write(res.encode())
    else:
        data = sys.stdin.buffer.read()
        sys.stdout.write(solve_all(data))


if __name__ == "__main__":
    main()
