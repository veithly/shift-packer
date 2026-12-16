"""Exact non-overlapping placements of finite integer stencils, Python 3.10+."""
from __future__ import annotations

from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from functools import lru_cache
from typing import TypeVar

K = TypeVar("K")
_State = tuple[tuple[int, int], ...]


def _integers(values: Iterable[int]) -> tuple[int, ...]:
    result = set()
    for value in values:
        if type(value) is not int:
            raise TypeError("positions must be integers, excluding booleans")
        result.add(value)
    return tuple(sorted(result))


@dataclass(frozen=True, init=False)
class Stencil:
    """At origin a, reserve every cell a + d for d in offsets."""

    offsets: tuple[int, ...]
    origins: tuple[int, ...]

    def __init__(self, offsets: Iterable[int], origins: Iterable[int]):
        object.__setattr__(self, "offsets", _integers(offsets))
        object.__setattr__(self, "origins", _integers(origins))
        if not self.offsets:
            raise ValueError("a stencil must reserve at least one cell")


def valid(jobs: Mapping[K, Stencil], placement: Mapping[K, int]) -> bool:
    """Check the answer by direct set arithmetic, independent of the solver."""
    if set(jobs) != set(placement):
        return False
    used = set()
    for name, stencil in jobs.items():
        origin = placement[name]
        if type(origin) is not int or origin not in stencil.origins:
            return False
        cells = {origin + d for d in stencil.offsets}
        if not used.isdisjoint(cells):
            return False
        used.update(cells)
    return True


def _indices(mask: int):
    while mask:
        bit = mask & -mask
        yield bit.bit_length() - 1
        mask ^= bit


def solve(jobs: Mapping[K, Stencil]) -> dict[K, int] | None:
    """Return one exact placement, or None precisely if there is no placement."""
    names = tuple(jobs)
    specs = [jobs[k] for k in names]
    if not all(isinstance(s, Stencil) for s in specs):
        raise TypeError("each job must be a Stencil")
    if any(not s.origins for s in specs):
        return None
    sizes = [len(s.offsets) for s in specs]
    # Masks index local choices, never the (possibly enormous) coordinates.
    cells = [
        [tuple(a + d for d in s.offsets) for a in s.origins]
        for s in specs
    ]
    by_cell = []
    for options in cells:
        index: dict[int, int] = {}
        for p, row in enumerate(options):
            for v in row:
                index[v] = index.get(v, 0) | (1 << p)
        by_cell.append(index)

    def conflicts(i: int, row: Iterable[int]) -> int:
        mask = 0
        for v in row:
            mask |= by_cell[i].get(v, 0)
        return mask

    def loose(state: _State) -> int | None:
        # Each cell can kill at most one origin for each offset of i.
        total = sum(sizes[j] for j, _ in state)
        for i, domain in state:
            if domain.bit_count() > (total - sizes[i]) * sizes[i]:
                return i
        # Tighten the bound separately for each potential blocker j.
        for i, domain in state:
            budget = domain.bit_count()
            for j, options in state:
                if i != j:
                    budget -= max(
                        (domain & conflicts(i, cells[j][p])).bit_count()
                        for p in _indices(options)
                    )
                    if budget <= 0:
                        break
            if budget > 0:
                return i
        return None

    def components(state: _State) -> list[_State] | None:
        """Split independent jobs and reject components with too few cells."""
        parent = {i: i for i, _ in state}

        def root(i):
            while i != parent[i]:
                parent[i] = parent[parent[i]]
                i = parent[i]
            return i

        owner = {}
        for i, domain in state:
            for p in _indices(domain):
                for v in cells[i][p]:
                    j = owner.setdefault(v, i)
                    parent[root(j)] = root(i)
        groups: dict[int, list[tuple[int, int]]] = {}
        for i, domain in state:
            groups.setdefault(root(i), []).append((i, domain))
        capacity = dict.fromkeys(groups, 0)
        for i in owner.values():
            capacity[root(i)] += 1
        for r, group in groups.items():
            if sum(sizes[i] for i, _ in group) > capacity[r]:
                return None
        return [tuple(group) for group in groups.values()]

    @lru_cache(maxsize=4096)
    def search(state: _State) -> _State | None:
        # In state each second field is a domain mask. In the returned
        # placement each second field is a single origin index.
        deferred = []
        while state:
            i = loose(state)
            if i is None:
                break
            deferred.append((i, dict(state)[i]))
            state = tuple(item for item in state if item[0] != i)
        result = []
        if state:
            parts = components(state)
            if parts is None:
                return None
            if len(parts) > 1:
                for part in parts:
                    sol = search(part)
                    if sol is None:
                        return None
                    result.extend(sol)
            else:
                i, dom = min(state, key=lambda row: row[1].bit_count())
                for p in _indices(dom):
                    child = tuple(
                        (j, options & ~conflicts(j, cells[i][p]))
                        for j, options in state if i != j
                    )
                    if any(not options for _, options in child):
                        continue
                    sol = search(child)
                    if sol is not None:
                        result.extend(sol)
                        result.append((i, p))
                        break
                else:
                    return None
        reserved = {v for j, p in result for v in cells[j][p]}
        for i, domain in reversed(deferred):
            # loose() proves this mask has a set bit, for *every* completion.
            available = domain & ~conflicts(i, reserved)
            p = next(_indices(available))
            result.append((i, p))
            reserved.update(cells[i][p])
        return tuple(result)

    initial = tuple((i, (1 << len(s.origins)) - 1) for i, s in enumerate(specs))
    answer = search(initial)
    if answer is None:
        return None
    indices = dict(answer)
    return {k: specs[i].origins[indices[i]] for i, k in enumerate(names)}
