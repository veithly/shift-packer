# shift-packer

Choose one allowed start for each job so that their occupied integer slots
are disjoint. Jobs can have holes, include setup before their start, and
use different calendars. Python 3.10+; standard library only.

A calibration reserves the slot at its start and the one two units later.
An inspection must run at 3. Selecting the earliest calibration would block
the inspection.

```python
>>> from shift_packer import Stencil, solve, valid
>>> jobs = {"calibration": Stencil([0, 2], [1, 2]), "inspection": Stencil([0], [3])}
>>> plan = solve(jobs)
>>> plan
{'calibration': 2, 'inspection': 3}
>>> valid(jobs, plan)
True
>>> jobs["extra"] = Stencil([-1], [5])
>>> solve(jobs) is None
True

```

## API

- `Stencil(offsets, origins)` consumes finite iterables of Python integers
  (not booleans), sorted and deduplicated independently. An origin `a`
  occupies the set `{a+d for d in offsets}`. Offsets must be nonempty.
  No origins means no possible placement. Negative values are fine.
- `solve(jobs)` takes a mapping from unique, hashable labels to stencils.
  It returns a dictionary of selected origins or `None` for infeasibility.
  It returns `{}` for an empty mapping and does not optimize makespan.
- `valid(jobs, plan)` checks a candidate mapping directly, without searching.

## Why the reductions are safe

For a job with k offsets, any one occupied cell blocks at most k of its
origins. If the other jobs reserve r cells in total and more than kr origins
remain, defer this job. Where that test is inconclusive, count exactly how
many origins each option of another job would block. Sum the maximum
blockage per other job. If this sum is smaller than the domain size, defer
again. Restore deferred jobs in reverse order: at least one choice survives
every possible completion of the remaining jobs.

For the residual problem, connect jobs that might share a cell. Distinct
components are independent; a component demanding more cells than it can
reach is impossible. Otherwise branch on a smallest domain and carry forward
only unblocked options, caching recent states. Masks index local options, not
coordinates. Very large coordinates are fine; many options per job can
require substantial memory. Hard instances still take exponential time.
Very deep irreducible search trees can hit Python's recursion limit.

## Tests

Run `python -m unittest -v` and `python -m doctest README.md`. The tests
include 2,500 seeded comparisons with a direct Cartesian-product oracle.

MIT licensed.
