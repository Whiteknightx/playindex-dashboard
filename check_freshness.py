"""Fail when a live site is down or its data is old. Run: python check_freshness.py"""
import json
import sys
import urllib.request
from datetime import datetime, timedelta, timezone

PLAYINDEX = "https://whiteknightx.github.io/playindex-dashboard/data"
PLAYBUILD = "https://whiteknightx.github.io/playbuild/data/genres"
GENRES = ["horror", "action", "rpg", "strategy", "simulation", "puzzle", "adventure"]


def get_json(url):
    with urllib.request.urlopen(url, timeout=30) as r:
        return json.load(r)


def too_old(stamp, max_age, now):
    try:
        return now - datetime.fromisoformat(stamp.replace("Z", "+00:00")) > max_age
    except (AttributeError, TypeError, ValueError):
        return True  # a missing or unreadable date counts as stale


def check(fetch, now):
    def status():
        if too_old(fetch(f"{PLAYINDEX}/status.json").get("last_run"), timedelta(hours=18), now):
            return "no monitor run in 18 hours"

    def newest(source, days):
        def run():
            entries = fetch(f"{PLAYINDEX}/{source}.json")
            if all(too_old(e.get("indexed_at"), timedelta(days=days), now) for e in entries):
                return f"no new games in {days} days"
        return run

    def genre(name):
        def run():
            data = fetch(f"{PLAYBUILD}/{name}.json")
            if not data.get("games"):
                return "no games"
            if too_old(data.get("generated_at"), timedelta(days=9), now):
                return "not rebuilt in 9 days"
        return run

    checks = {"PlayIndex status": status,
              "PlayIndex steam": newest("steam", 3),
              "PlayIndex itch.io": newest("itchio", 2)}
    checks.update({f"PlayBuild {g}": genre(g) for g in GENRES})
    failures = []
    for name, run in checks.items():
        try:
            problem = run()
        except Exception as e:
            problem = f"could not load ({e})"
        if problem:
            failures.append(f"{name}: {problem}")
    return failures


if __name__ == "__main__":
    failures = check(get_json, datetime.now(timezone.utc))
    print("\n".join(failures) or "All data is fresh")
    sys.exit(1 if failures else 0)
