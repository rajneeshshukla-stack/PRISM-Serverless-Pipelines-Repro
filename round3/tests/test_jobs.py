#!/usr/bin/env python3
"""The job runner: every job is answered once, crashes are reported, and nothing stalls.    python -m unittest round3/tests/test_jobs.py"""
import os
import sys
import time
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from prism_r3 import jobs  # noqa: E402


def work(i, how):
    if how == "raise":
        raise ValueError(f"job {i}")
    if how == "die":
        os._exit(7)
    if how == "big":
        return "x" * 5_000_000
    time.sleep(0.05 * (i % 3))
    return i * i


class TestJobs(unittest.TestCase):
    def test_many_jobs_with_failures(self):
        todo = [(i, {3: "raise", 7: "die", 11: "big"}.get(i, "ok")) for i in range(24)]
        got = {j[0]: (ok, r) for j, ok, r in jobs.run(work, todo, 3)}
        self.assertEqual(sorted(got), list(range(24)))
        self.assertTrue(all(got[i] == (True, i * i) for i in range(24) if i not in (3, 7, 11)))
        self.assertEqual((got[3][0], "ValueError: job 3" in got[3][1]), (False, True))
        self.assertEqual((got[7][0], "code 7" in got[7][1]), (False, True))
        self.assertEqual((got[11][0], len(got[11][1])), (True, 5_000_000))


if __name__ == "__main__":
    unittest.main()
