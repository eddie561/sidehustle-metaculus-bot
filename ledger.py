"""
A local record of questions the bot has already answered, plus a lock so two
runs never overlap. Metaculus also tells the bot which questions it already
forecast; this ledger is a second check so a question is never answered twice.
"""
from __future__ import annotations

import fcntl
import json
import os
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path


class Ledger:
    def __init__(self, path: Path):
        self.path = path
        self._data: dict[str, dict] = {}
        if path.exists():
            self._data = json.loads(path.read_text() or "{}")

    def has(self, question_id: int | str) -> bool:
        return str(question_id) in self._data

    def add(self, question_id: int | str, url: str = "", tournament: str = "") -> None:
        self._data[str(question_id)] = {
            "url": url,
            "tournament": str(tournament),
            "answered_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        }
        self._save()

    def __len__(self) -> int:
        return len(self._data)

    def _save(self) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        tmp = self.path.with_suffix(".tmp")
        tmp.write_text(json.dumps(self._data, indent=1, sort_keys=True))
        os.replace(tmp, self.path)


class AlreadyRunning(Exception):
    pass


@contextmanager
def run_lock(path: Path):
    """Non-blocking exclusive lock; raises AlreadyRunning if another run holds it."""
    path.parent.mkdir(parents=True, exist_ok=True)
    f = open(path, "w")
    try:
        try:
            fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError as e:
            raise AlreadyRunning(str(path)) from e
        f.write(str(os.getpid()))
        f.flush()
        yield
    finally:
        try:
            fcntl.flock(f, fcntl.LOCK_UN)
        finally:
            f.close()
