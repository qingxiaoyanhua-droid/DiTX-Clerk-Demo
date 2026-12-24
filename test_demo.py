from __future__ import annotations

import sqlite3
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from pathlib import Path

from meeting_demo import HISTORY, Decision, enqueue, resolve


class MeetingDemoTests(unittest.TestCase):
    def test_as_of(self) -> None:
        self.assertEqual(resolve(HISTORY, "atlas", as_of=1), HISTORY[0])

    def test_unconfirmed_even_with_matching_approval(self) -> None:
        with closing(sqlite3.connect(":memory:")) as db:
            with self.assertRaises(PermissionError):
                enqueue(db, "A", HISTORY[2], HISTORY[2])

    def test_confirmed_in_scope(self) -> None:
        self.assertEqual(resolve(HISTORY[::-1], "atlas"), HISTORY[1])

    def test_missing(self) -> None:
        with self.assertRaises(LookupError):
            resolve(HISTORY, "unknown")

    def test_conflict(self) -> None:
        with self.assertRaises(ValueError):
            resolve((*HISTORY, Decision("atlas", "M05", 2, "Lin")), "atlas")

    def test_stale_or_missing_approval(self) -> None:
        with closing(sqlite3.connect(":memory:")) as db:
            for approval in (None, HISTORY[0]):
                with self.assertRaises(PermissionError):
                    enqueue(db, "A", HISTORY[1], approval)

    def test_changed_payload(self) -> None:
        with closing(sqlite3.connect(":memory:")) as db:
            enqueue(db, "A", HISTORY[0], HISTORY[0])
            with self.assertRaises(ValueError):
                enqueue(db, "A", HISTORY[1], HISTORY[1])

    def test_parallel_replay(self) -> None:
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "queue.db"

            def submit(_: int) -> bool:
                with closing(sqlite3.connect(path)) as db:
                    return enqueue(db, "A", HISTORY[1], HISTORY[1])

            with ThreadPoolExecutor(max_workers=4) as pool:
                self.assertEqual(sum(pool.map(submit, range(8))), 1)
            self.assertFalse(submit(9))
