"""Redis-backed auth session and attempt storage."""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from typing import Any, Protocol

from redis import Redis


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


def _decode(value: str | bytes) -> str:
    return value.decode("utf-8") if isinstance(value, bytes) else value


class AuthStore(Protocol):
    def store_session(self, session_id: str, user_id: str, payload: dict[str, Any], ttl_seconds: int) -> None: ...
    def lookup_session(self, session_id: str) -> dict[str, Any] | None: ...
    def lookup_session_id_by_refresh_hash(self, refresh_hash: str) -> str | None: ...
    def index_refresh_hash(self, session_id: str, refresh_hash: str, ttl_seconds: int) -> None: ...
    def list_user_sessions(self, user_id: str) -> list[dict[str, Any]]: ...
    def revoke_session(self, session_id: str, user_id: str | None = None) -> None: ...
    def revoke_user_sessions(self, user_id: str) -> None: ...
    def cleanup(self) -> None: ...
    def increment_counter(self, key: str, ttl_seconds: int) -> int: ...
    def get_counter(self, key: str) -> int: ...
    def clear_counter(self, key: str) -> None: ...


@dataclass(slots=True)
class InMemoryAuthStore:
    sessions: dict[str, dict[str, Any]] = field(default_factory=dict)
    user_sessions: dict[str, set[str]] = field(default_factory=dict)
    refresh_hash_to_session: dict[str, str] = field(default_factory=dict)
    session_refresh_hashes: dict[str, set[str]] = field(default_factory=dict)
    counters: dict[str, tuple[int, datetime]] = field(default_factory=dict)

    def store_session(self, session_id: str, user_id: str, payload: dict[str, Any], ttl_seconds: int) -> None:
        payload = dict(payload)
        payload["expires_at"] = _utcnow() + timedelta(seconds=ttl_seconds)
        self.sessions[session_id] = payload
        self.user_sessions.setdefault(user_id, set()).add(session_id)
        refresh_hash = payload.get("refresh_hash")
        if isinstance(refresh_hash, str) and refresh_hash:
            self.index_refresh_hash(session_id, refresh_hash, ttl_seconds)

    def lookup_session(self, session_id: str) -> dict[str, Any] | None:
        payload = self.sessions.get(session_id)
        if payload is None:
            return None
        expires_at = payload.get("expires_at")
        if isinstance(expires_at, datetime) and expires_at < _utcnow():
            self.revoke_session(session_id)
            return None
        return dict(payload)

    def lookup_session_id_by_refresh_hash(self, refresh_hash: str) -> str | None:
        return self.refresh_hash_to_session.get(refresh_hash)

    def index_refresh_hash(self, session_id: str, refresh_hash: str, ttl_seconds: int) -> None:
        self.refresh_hash_to_session[refresh_hash] = session_id
        self.session_refresh_hashes.setdefault(session_id, set()).add(refresh_hash)

    def list_user_sessions(self, user_id: str) -> list[dict[str, Any]]:
        sessions: list[dict[str, Any]] = []
        for session_id in list(self.user_sessions.get(user_id, set())):
            session = self.lookup_session(session_id)
            if session is not None:
                session["session_id"] = session_id
                sessions.append(session)
        return sessions

    def revoke_session(self, session_id: str, user_id: str | None = None) -> None:
        payload = self.sessions.pop(session_id, None)
        resolved_user_id = user_id or (str(payload.get("user_id")) if payload else None)
        if resolved_user_id is not None:
            self.user_sessions.get(resolved_user_id, set()).discard(session_id)
        for refresh_hash in self.session_refresh_hashes.pop(session_id, set()):
            self.refresh_hash_to_session.pop(refresh_hash, None)

    def revoke_user_sessions(self, user_id: str) -> None:
        for session_id in list(self.user_sessions.get(user_id, set())):
            self.revoke_session(session_id, user_id)
        self.user_sessions.pop(user_id, None)

    def cleanup(self) -> None:
        for session_id in list(self.sessions):
            self.lookup_session(session_id)

    def increment_counter(self, key: str, ttl_seconds: int) -> int:
        current_count, expires_at = self.counters.get(key, (0, _utcnow()))
        if expires_at < _utcnow():
            current_count = 0
        current_count += 1
        self.counters[key] = (current_count, _utcnow() + timedelta(seconds=ttl_seconds))
        return current_count

    def get_counter(self, key: str) -> int:
        current_count, expires_at = self.counters.get(key, (0, _utcnow()))
        if expires_at < _utcnow():
            return 0
        return current_count

    def clear_counter(self, key: str) -> None:
        self.counters.pop(key, None)


class RedisAuthStore:
    def __init__(self, client: Redis):
        self.client = client

    @staticmethod
    def _session_refresh_hashes_key(session_id: str) -> str:
        return f"session_refresh_hashes:{session_id}"

    @staticmethod
    def _refresh_hash_key(refresh_hash: str) -> str:
        return f"refresh_hash:{refresh_hash}"

    def store_session(self, session_id: str, user_id: str, payload: dict[str, Any], ttl_seconds: int) -> None:
        session_key = f"session:{session_id}"
        user_key = f"user_sessions:{user_id}"
        encoded_payload = json.dumps({**payload, "session_id": session_id})
        pipe = self.client.pipeline()
        pipe.set(session_key, encoded_payload, ex=ttl_seconds)
        pipe.sadd(user_key, session_id)
        pipe.expire(user_key, ttl_seconds)
        refresh_hash = payload.get("refresh_hash")
        if isinstance(refresh_hash, str) and refresh_hash:
            pipe.set(self._refresh_hash_key(refresh_hash), session_id, ex=ttl_seconds)
            pipe.sadd(self._session_refresh_hashes_key(session_id), refresh_hash)
            pipe.expire(self._session_refresh_hashes_key(session_id), ttl_seconds)
        pipe.execute()

    def lookup_session(self, session_id: str) -> dict[str, Any] | None:
        raw_value = self.client.get(f"session:{session_id}")
        return json.loads(raw_value) if raw_value else None

    def lookup_session_id_by_refresh_hash(self, refresh_hash: str) -> str | None:
        raw_value = self.client.get(self._refresh_hash_key(refresh_hash))
        return _decode(raw_value) if raw_value else None

    def index_refresh_hash(self, session_id: str, refresh_hash: str, ttl_seconds: int) -> None:
        pipe = self.client.pipeline()
        pipe.set(self._refresh_hash_key(refresh_hash), session_id, ex=ttl_seconds)
        pipe.sadd(self._session_refresh_hashes_key(session_id), refresh_hash)
        pipe.expire(self._session_refresh_hashes_key(session_id), ttl_seconds)
        pipe.execute()

    def list_user_sessions(self, user_id: str) -> list[dict[str, Any]]:
        sessions: list[dict[str, Any]] = []
        for session_id in self.client.smembers(f"user_sessions:{user_id}"):
            session = self.lookup_session(_decode(session_id))
            if session is not None:
                sessions.append(session)
        return sessions

    def revoke_session(self, session_id: str, user_id: str | None = None) -> None:
        session = self.lookup_session(session_id)
        resolved_user_id = user_id or (str(session.get("user_id")) if session else None)
        refresh_hashes = list(self.client.smembers(self._session_refresh_hashes_key(session_id)))
        pipe = self.client.pipeline()
        pipe.delete(f"session:{session_id}")
        pipe.delete(self._session_refresh_hashes_key(session_id))
        for refresh_hash in refresh_hashes:
            pipe.delete(self._refresh_hash_key(_decode(refresh_hash)))
        if resolved_user_id is not None:
            pipe.srem(f"user_sessions:{resolved_user_id}", session_id)
        pipe.execute()

    def revoke_user_sessions(self, user_id: str) -> None:
        session_ids = list(self.client.smembers(f"user_sessions:{user_id}"))
        for session_id in session_ids:
            self.revoke_session(_decode(session_id), user_id)
        self.client.delete(f"user_sessions:{user_id}")

    def cleanup(self) -> None:
        for user_key in self.client.scan_iter(match="user_sessions:*"):
            user_key = user_key if isinstance(user_key, str) else user_key.decode("utf-8")
            for session_id in list(self.client.smembers(user_key)):
                if not self.client.exists(f"session:{_decode(session_id)}"):
                    self.client.srem(user_key, session_id)

    def increment_counter(self, key: str, ttl_seconds: int) -> int:
        value = self.client.incr(key)
        if value == 1:
            self.client.expire(key, ttl_seconds)
        return int(value)

    def get_counter(self, key: str) -> int:
        raw_value = self.client.get(key)
        return int(raw_value) if raw_value else 0

    def clear_counter(self, key: str) -> None:
        self.client.delete(key)
