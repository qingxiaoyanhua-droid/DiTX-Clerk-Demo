"""Compare evidence selection against a deliberately simple baseline."""
from __future__ import annotations

import json
from pathlib import Path

from meeting_demo import HISTORY, Decision, resolve


def replay(case: dict, *, baseline: bool) -> dict:
    history = HISTORY
    if "extra" in case:
        history += (Decision(**case["extra"]),)
    project, cutoff = case["project"], case.get("as_of")
    scope = [
        d for d in history if d.project == project
        and (cutoff is None or d.revision <= cutoff)
    ]
    if baseline:
        selected = max(scope, key=lambda d: d.revision, default=None)
        status = "resolved" if selected else "missing"
    else:
        selected = None
        try:
            selected = resolve(history, project, as_of=cutoff)
            status = "resolved"
        except LookupError:
            status = "missing"
        except ValueError:
            status = "conflict"
    actual = [status, selected.owner if selected else None, selected.meeting if selected else None]
    return {
        "case": case["id"],
        "scope": [d.meeting for d in scope],
        "unconfirmed": [d.meeting for d in scope if not d.confirmed],
        "actual": actual,
        "expected": case["expected"],
        "passed": actual == case["expected"],
    }


def main() -> int:
    cases = json.loads(Path(__file__).with_name("golden.json").read_text(encoding="utf8"))
    if not cases or len({c["id"] for c in cases}) != len(cases):
        raise ValueError("Expected non-empty cases with unique IDs")
    for baseline in (True, False):
        policy = "latest-mention" if baseline else "confirmed-only"
        traces = [replay(case, baseline=baseline) for case in cases]
        for trace in traces:
            print(json.dumps({"policy": policy, **trace}))
        passed = sum(t["passed"] for t in traces)
        print(f"{policy}: {passed}/{len(cases)}")
    return int(passed != len(cases))


if __name__ == "__main__":
    raise SystemExit(main())
