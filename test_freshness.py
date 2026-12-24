"""Run: python -m unittest -v"""
import unittest
from datetime import datetime, timedelta, timezone

import check_freshness as c

NOW = datetime(2026, 12, 24, tzinfo=timezone.utc)


def site(age):
    stamp = (NOW - age).strftime("%Y-%m-%dT%H:%M:%SZ")

    def fetch(url):
        if url.endswith("status.json"):
            return {"last_run": stamp}
        if "/genres/" in url:
            return {"generated_at": stamp, "games": [1]}
        return [{"indexed_at": stamp}]
    return fetch


class Freshness(unittest.TestCase):
    def test_fresh(self):
        self.assertEqual(c.check(site(timedelta(hours=1)), NOW), [])

    def test_stale(self):
        self.assertEqual(len(c.check(site(timedelta(days=30)), NOW)), 10)

    def test_unreachable_is_a_failure(self):
        def down(url):
            raise OSError("404")
        self.assertEqual(len(c.check(down, NOW)), 10)


if __name__ == "__main__":
    unittest.main()
