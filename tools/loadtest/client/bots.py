"""
The signed-in bots, read from .bot-sessions.json (made by
`manage.py bot_sessions`). Each simulated user takes the next one.
"""
import itertools
import json
import threading
from dataclasses import dataclass
from pathlib import Path

SESSIONS_FILE = Path(__file__).resolve().parents[1] / ".bot-sessions.json"


@dataclass(frozen=True)
class Bot:
    id: str
    username: str
    session: str


class BotPool:
    _lock = threading.Lock()

    def __init__(self, path: Path = SESSIONS_FILE):
        if not path.exists():
            raise SystemExit(
                f"{path.name} not found. Run in backend/api: uv run python manage.py bot_sessions"
            )
        data = json.loads(path.read_text())
        self.cookie_name: str = data["cookie_name"]
        self.bots = [Bot(**b) for b in data["bots"]]
        if not self.bots:
            raise SystemExit("No bots in the sessions file. Run seed_bots, then bot_sessions.")
        self._next = itertools.cycle(self.bots)

    def take(self) -> Bot:
        """Next bot. With more simulated users than bots, bots are shared."""
        with self._lock:
            return next(self._next)

    def ids(self) -> list[str]:
        return [b.id for b in self.bots]
