import itertools
import random
import unittest

from shift_packer import Stencil, solve, valid


def exhaustive(jobs):
    for anchors in itertools.product(*(s.origins for s in jobs.values())):
        flat = [a + d for a, s in zip(anchors, jobs.values()) for d in s.offsets]
        if len(set(flat)) == len(flat):
            return True
    return False


class ShiftTests(unittest.TestCase):
    def test_empty(self):
        self.assertEqual(solve({}), {})
        self.assertIsNone(solve({"missing": Stencil([0], [])}))

    def test_wrong_types(self):
        with self.assertRaises(ValueError):
            Stencil([], [0])
        for bad in (True, 1.0, "1", None):
            with self.assertRaises(TypeError):
                Stencil([0, bad], [0])
            with self.assertRaises(TypeError):
                Stencil([0], [bad])
        with self.assertRaises(TypeError):
            solve({"wrong": ([0], [1])})

    def test_sparse_and_duplicates(self):
        n = 10**120
        s = Stencil((x for x in [4, -2, 4]), [n, -n, n])
        self.assertEqual(s.offsets, (-2, 4))
        self.assertEqual(s.origins, (-n, n))
        jobs = {None: s, ("fixed", 1): Stencil([-2], [-n])}
        self.assertEqual(solve(jobs), {None: n, ("fixed", 1): -n})

    def test_verify(self):
        jobs = {"A": Stencil([0, 2], [1, 2]), "B": Stencil([0], [3])}
        self.assertTrue(valid(jobs, {"A": 2, "B": 3}))
        for bad in ({"A": 1}, {"A": 2, "B": 3, "C": 4}, {"A": 1, "B": 3},
                    {"A": True, "B": 3}, {"A": 2, "B": 0}):
            self.assertFalse(valid(jobs, bad))

    def test_components_and_deficiency(self):
        jobs = {i: Stencil([0], range(3)) for i in range(4)}
        jobs.update({k: Stencil([0, 5], [10, 15, 20]) for k in "ab"})
        self.assertIsNone(solve(jobs))
        del jobs[3]
        self.assertTrue(valid(jobs, solve(jobs)))

    def test_spare_capacity_does_not_imply_feasible(self):
        # All six possible cells are present but every pair of options overlaps.
        jobs = {"A": Stencil([0, 1, 2], [0, 3]),
                "B": Stencil([0, 3], [0, 1, 2])}
        self.assertIsNone(solve(jobs))

    def test_loose_reconstruction(self):
        jobs = {i: Stencil([0, 2, 4], range(260)) for i in range(25)}
        result = solve(jobs)
        self.assertTrue(valid(jobs, result))
        self.assertEqual(result, solve(jobs))

    def test_against_exhaustion(self):
        rng = random.Random(0x2A5C)
        for _ in range(2500):
            jobs = {
                i: Stencil(rng.sample(range(-3, 5), rng.randint(1, 4)),
                           rng.sample(range(-5, 5), rng.randint(1, 4)))
                for i in range(rng.randrange(7))
            }
            answer = solve(jobs)
            self.assertEqual(answer is not None, exhaustive(jobs), jobs)
            if answer is not None:
                self.assertTrue(valid(jobs, answer), (jobs, answer))


if __name__ == "__main__":
    unittest.main()
