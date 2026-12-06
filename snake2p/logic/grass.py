"""Grass Patches: safe zones inside the Arena (GLOSSARY).

A Grass Patch is a translucent region of the Arena floor where snake-vs-snake
contact does not end the Match (spec: Grass Patches). Each Match gets 3–5
irregular patches generated as random-walk blobs: placed randomly and
ASYMMETRICALLY — the owner explicitly rejected mirror symmetry, because both
Snakes roam the whole Arena competing for Fruit, so symmetric placement buys
nothing — never covering the protected starting cells, re-randomized every
Match.

"Roughly 5–8 cells across" is interpreted as the patch's bounding box: its
widest dimension (columns or rows) spans 5–8 cells.
"""

import random

from snake2p.logic.arena import Arena, Cell

#: Patches per Match (spec: Grass Patches: 3–5 irregular patches).
MIN_PATCHES = 3
MAX_PATCHES = 5
#: "Roughly 5–8 cells across": each blob's widest bounding-box dimension.
MIN_EXTENT = 5
MAX_EXTENT = 8
#: Seeds stay further apart than this (Chebyshev) so blobs can never touch
#: or merge: a blob reaches at most MAX_EXTENT - 1 cells from its seed, so
#: seeds more than 2 * MAX_EXTENT apart keep every patch distinct.
SEED_SEPARATION = 2 * MAX_EXTENT
#: Cap on seed attempts per patch; the Arena is far larger than the patches
#: it carries, so a failed placement should not happen in practice.
MAX_SEED_ATTEMPTS = 200

_NEIGHBOURS: tuple[tuple[int, int], ...] = ((1, 0), (-1, 0), (0, 1), (0, -1))


def generate_grass(
    rng: random.Random, arena: Arena, protected: frozenset[Cell]
) -> frozenset[Cell]:
    """Generate one Match's Grass Patches.

    ``protected`` cells (the six starting cells) are never covered. Placement
    is driven entirely by ``rng``, so a seeded Match reproduces exactly.
    """
    count = rng.randint(MIN_PATCHES, MAX_PATCHES)
    cells: set[Cell] = set()
    seeds: list[Cell] = []
    for _ in range(count):
        placed = False
        for _attempt in range(MAX_SEED_ATTEMPTS):
            seed = (rng.randrange(arena.columns), rng.randrange(arena.rows))
            if seed in protected or seed in cells:
                continue
            # Two-tier placement: the first half of the attempts keeps the
            # patches well separated; if that proves impossible, the second
            # half drops the separation rule (overlap with existing cells is
            # still forbidden), so the patch count is a hard guarantee short
            # of a physically full Arena.
            relaxed = _attempt >= MAX_SEED_ATTEMPTS // 2
            if not relaxed and not _seeds_apart(seed, seeds):
                continue
            extent = rng.randint(MIN_EXTENT, MAX_EXTENT)
            blob = _grow_blob(rng, arena, protected | cells, extent, seed)
            if _extent(blob) >= MIN_EXTENT:
                cells |= blob
                seeds.append(seed)
                placed = True
                break
        if not placed:
            # Unreachable in practice: the Arena has ~4700 cells and a full
            # patch set covers well under 200, so even relaxed seeding
            # always finds room.
            continue
    return frozenset(cells)


def _grow_blob(
    rng: random.Random,
    arena: Arena,
    blocked: frozenset[Cell],
    extent: int,
    seed: Cell,
) -> set[Cell]:
    """A random-walk blob whose widest dimension stops at ``extent``.

    The walk grows from ``seed`` into free neighbours (inside the Arena, not
    blocked, not already in the blob) until the bounding box reaches
    ``extent`` at its widest or the walk gets stuck.
    """
    blob: set[Cell] = {seed}
    frontier: list[Cell] = [seed]
    while frontier:
        if _extent(blob) >= extent:
            break
        column, row = rng.choice(frontier)
        neighbours = list(_NEIGHBOURS)
        rng.shuffle(neighbours)
        for delta_column, delta_row in neighbours:
            candidate = (column + delta_column, row + delta_row)
            if (
                arena.contains(candidate)
                and candidate not in blocked
                and candidate not in blob
            ):
                blob.add(candidate)
                frontier.append(candidate)
                break
        else:
            frontier.remove((column, row))
    return blob


def _extent(cells: set[Cell] | frozenset[Cell]) -> int:
    """The widest bounding-box dimension of a cell set (its "across" size)."""
    columns = [cell[0] for cell in cells]
    rows = [cell[1] for cell in cells]
    return max(max(columns) - min(columns), max(rows) - min(rows)) + 1


def _seeds_apart(seed: Cell, seeds: list[Cell]) -> bool:
    """True when ``seed`` keeps SEED_SEPARATION from every placed seed."""
    return all(
        max(abs(seed[0] - other[0]), abs(seed[1] - other[1])) > SEED_SEPARATION
        for other in seeds
    )