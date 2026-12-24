"""Replay a fictional meeting decision with an explicit approval boundary."""
from __future__ import annotations

import sqlite3
from dataclasses import dataclass


@dataclass(frozen=True)
class Decision:
    project: str
    meeting: str
    revision: int
    owner: str
    confirmed: bool = True


HISTORY = (
    Decision("atlas", "M01", 1, "Lin"),
    Decision("atlas", "M02", 2, "Zhou"),
    Decision("atlas", "M03", 3, "Chen", confirmed=False),
    Decision("breeze", "M04", 4, "Lin"),
)


def resolve(
    history: tuple[Decision, ...], project: str, *, as_of: int | None = None
) -> Decision:
    candidates = [
        d for d in history
        if d.project == project and d.confirmed
        and (as_of is None or d.revision <= as_of)
    ]
    if not candidates:
        raise LookupError("No confirmed evidence. Request clarification.")
    latest = max(d.revision for d in candidates)
    matches = {d for d in candidates if d.revision == latest}
    if len(matches) != 1:
        raise ValueError("Conflicting evidence. Request review.")
    return matches.pop()


def enqueue(db: sqlite3.Connection, action_id: str, current: Decision,
            approved: Decision | None) -> bool:
    """Queue one fixed action per ID. Approval is supplied by a simulated reviewer."""
    if not action_id.strip():
        raise ValueError("Missing action ID")
    if not current.confirmed or approved != current:
        raise PermissionError("Approval missing or stale")
    payload = (current.project, current.meeting, current.revision, current.owner)
    with db:
        db.execute("""CREATE TABLE IF NOT EXISTS pending (
            action_id TEXT PRIMARY KEY, project TEXT, meeting TEXT, revision INTEGER, owner TEXT
        )""")
        inserted = db.execute(
            "INSERT INTO pending VALUES (?, ?, ?, ?, ?) ON CONFLICT(action_id) DO NOTHING",
            (action_id, *payload),
        ).rowcount
        if not inserted:
            previous = db.execute(
                "SELECT project, meeting, revision, owner FROM pending WHERE action_id = ?",
                (action_id,),
            ).fetchone()
            if previous != payload:
                raise ValueError("Action ID reused for a different decision")
    return bool(inserted)


if __name__ == "__main__":
    decision = resolve(HISTORY, "atlas")
    print(f"atlas -> {decision.owner} (evidence: {decision.meeting})")
    connection = sqlite3.connect(":memory:")
    try:
        for approval in (HISTORY[0], HISTORY[1], HISTORY[1]):
            try:
                queued = enqueue(connection, "atlas-review", decision, approval)
                print("queued" if queued else "duplicate skipped")
            except PermissionError as error:
                print(error)
    finally:
        connection.close()
