"""
session_store.py

Minimal in-memory store for per-session state, so follow-up questions can
reference earlier answers in the same session.

Each session stores two things separately, on purpose:
  - context: the business_context string, pinned for the life of the session.
             It is re-sent on every request (via the system message) and is
             NEVER trimmed, so a long conversation can never "forget" the
             underlying business data.
  - messages: the back-and-forth user/assistant Q&A turns. This list IS
              trimmed (oldest first) once it passes max_history_messages, to
              keep prompts from growing unbounded — trimming this only loses
              old small talk, never the business data itself.

IMPORTANT LIMITATIONS (fine for development/demo/single-instance use):
- History is lost when the server process restarts.
- History is NOT shared across multiple worker processes
  (e.g. `uvicorn app.main:app --workers 4`) — each worker has its own memory,
  so a session could "forget" if a later request lands on a different worker.

For production with multiple workers, autoscaling, or persistence across
restarts, swap this out for Redis or a database. The interface below is
intentionally small so that swap only requires touching this file.
"""

import threading
import time
from typing import Dict, List, Optional

from app.config import settings


class SessionStore:
    def __init__(self) -> None:
        self._lock = threading.Lock()
        # session_id -> {"context": str | None, "messages": [...], "last_active": float}
        self._sessions: Dict[str, Dict] = {}

    def get_context(self, session_id: str) -> Optional[str]:
        """Returns the pinned business_context string for a session, or None
        if the session doesn't exist yet (i.e. it's a new conversation)."""
        with self._lock:
            self._evict_expired()
            session = self._sessions.get(session_id)
            return session["context"] if session else None

    def set_context(self, session_id: str, business_context: str) -> None:
        """Sets/updates the pinned business_context for a session."""
        with self._lock:
            session = self._sessions.setdefault(
                session_id, {"context": None, "messages": [], "last_active": time.time()}
            )
            session["context"] = business_context
            session["last_active"] = time.time()

    def get_history(self, session_id: str) -> List[dict]:
        """Returns the stored Q&A messages for a session, oldest first."""
        with self._lock:
            self._evict_expired()
            session = self._sessions.get(session_id)
            return list(session["messages"]) if session else []

    def append(self, session_id: str, role: str, content: str) -> None:
        """Adds one Q&A message, trimming the oldest ones past max_history_messages."""
        with self._lock:
            session = self._sessions.setdefault(
                session_id, {"context": None, "messages": [], "last_active": time.time()}
            )
            session["messages"].append({"role": role, "content": content})
            session["last_active"] = time.time()

            max_messages = settings.max_history_messages
            if len(session["messages"]) > max_messages:
                session["messages"] = session["messages"][-max_messages:]

    def reset(self, session_id: str) -> bool:
        """Deletes a session entirely (context + history). Returns True if it existed."""
        with self._lock:
            return self._sessions.pop(session_id, None) is not None

    def _evict_expired(self) -> None:
        """Drops sessions idle longer than session_ttl_minutes. Runs opportunistically
        on read, not as a background job."""
        cutoff = time.time() - settings.session_ttl_minutes * 60
        expired = [sid for sid, s in self._sessions.items() if s["last_active"] < cutoff]
        for sid in expired:
            del self._sessions[sid]


# Single shared instance used by the app.
store = SessionStore()
