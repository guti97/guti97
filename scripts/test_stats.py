"""Self-check: python3 scripts/test_stats.py"""
import xml.dom.minidom
from datetime import date, timedelta

from stats import language_shares, render


def repo(private=False, **langs):
    return {"isPrivate": private, "languages": {"edges": [{"size": s, "node": {"name": n, "color": None if n == "Shell" else "#3572A5"}} for n, s in langs.items()]}}


def user(repos, counts):
    start = date(2026, 1, 4)
    weeks = [{"firstDay": str(start + timedelta(weeks=i)), "contributionDays": [{"contributionCount": n}]} for i, n in enumerate(counts)]
    return {
        "repositories": {"nodes": repos},
        "contributionsCollection": {
            "contributionCalendar": {"totalContributions": sum(counts), "weeks": weeks},
        },
    }


# a huge notebook counts as much as a small Python repo, empty repos are ignored
assert [(n, p) for n, _, p in language_shares([repo(Notebook=10**9), repo(Python=10), repo()])] == [("Notebook", 50), ("Python", 50)]
many = language_shares([repo(**{f"L{i}": i + 1 for i in range(12)})])
assert len(many) == 12 and abs(sum(p for *_, p in many) - 100) < 1e-9

sample = user([repo(True, Python=80, HTML=20), repo(**{"C++": 70, "Python": 30}), repo(Kotlin=9, Java=1), repo(**{"<&>": 5, "Shell": 5, "CSS": 3})],
              [(i * 7) % 23 for i in range(53)])
for data in (sample, user([], []), user([repo()], [0] * 53)):
    xml.dom.minidom.parseString(render(data))
assert "public + private" in render(sample) and "public + private" not in render(user([], []))
print("ok")
