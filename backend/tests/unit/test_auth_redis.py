from __future__ import annotations

import unittest

import fakeredis

from app.adapters.redis.auth_store import RedisAuthStore
from app.services.auth import AttemptService
from tests.auth_test_utils import build_settings


class RedisAuthStoreTests(unittest.TestCase):
    def setUp(self) -> None:
        self.client = fakeredis.FakeRedis()
        self.store = RedisAuthStore(self.client)

    def test_session_keys_and_cleanup(self) -> None:
        session_id = "session-123"
        user_id = "user-456"

        self.store.store_session(
            session_id=session_id,
            user_id=user_id,
            payload={"user_id": user_id, "status": "ACTIVE", "role": "LEARNER"},
            ttl_seconds=60,
        )

        key_names = {key.decode("utf-8") for key in self.client.keys("*")}
        self.assertIn(f"session:{session_id}", key_names)
        self.assertIn(f"user_sessions:{user_id}", key_names)
        self.assertGreater(self.client.ttl(f"session:{session_id}"), 0)

        session = self.store.lookup_session(session_id)
        self.assertEqual(session["session_id"], session_id)
        self.assertEqual(self.store.list_user_sessions(user_id)[0]["session_id"], session_id)

        self.client.delete(f"session:{session_id}")
        self.store.cleanup()
        self.assertEqual(self.client.smembers(f"user_sessions:{user_id}"), set())

    def test_counter_ttl_and_revocation(self) -> None:
        login_key = "login_attempt_ip:203.0.113.9"
        self.assertEqual(self.store.increment_counter(login_key, 60), 1)
        self.assertEqual(self.store.get_counter(login_key), 1)
        self.assertGreater(self.client.ttl(login_key), 0)

        self.store.clear_counter(login_key)
        self.assertEqual(self.store.get_counter(login_key), 0)

        session_id = "session-999"
        user_id = "user-999"
        self.store.store_session(
            session_id=session_id,
            user_id=user_id,
            payload={"user_id": user_id, "status": "ACTIVE", "role": "LEARNER"},
            ttl_seconds=60,
        )
        self.store.revoke_session(session_id, user_id)
        self.assertIsNone(self.store.lookup_session(session_id))
        self.assertEqual(self.client.smembers(f"user_sessions:{user_id}"), set())

    def test_expected_auth_attempt_keys_have_ttl_and_clear_cleanly(self) -> None:
        settings = build_settings()
        attempts = AttemptService(self.store, settings)

        attempts.record_login_failure(ip="203.0.113.9", user="learner@example.com")
        self.assertTrue(attempts.allow_password_reset(user="learner@example.com"))
        self.assertTrue(attempts.allow_email_verification(user="learner@example.com"))
        self.assertTrue(attempts.allow_refresh(session="session-abc"))

        expected_keys = {
            "login_attempt_ip:203.0.113.9",
            "login_attempt_user:learner@example.com",
            "password_reset_attempt:learner@example.com",
            "verify_attempt:learner@example.com",
            "refresh_attempt:session-abc",
        }
        actual_keys = {key.decode("utf-8") for key in self.client.keys("*")}
        self.assertTrue(expected_keys.issubset(actual_keys))
        for key in expected_keys:
            self.assertGreater(self.client.ttl(key), 0)

        attempts.clear_login_attempts(ip="203.0.113.9", user="learner@example.com")
        self.store.clear_counter("password_reset_attempt:learner@example.com")
        self.store.clear_counter("verify_attempt:learner@example.com")
        self.store.clear_counter("refresh_attempt:session-abc")
        self.assertEqual(self.client.keys("*"), [])

    def test_user_session_rotation_and_revoke_all_leave_no_orphans(self) -> None:
        user_id = "user-rotation"
        session_ids = ["session-a", "session-b", "session-c"]
        for session_id in session_ids:
            self.store.store_session(
                session_id=session_id,
                user_id=user_id,
                payload={"user_id": user_id, "status": "ACTIVE", "role": "LEARNER"},
                ttl_seconds=60,
            )

        self.assertEqual({row["session_id"] for row in self.store.list_user_sessions(user_id)}, set(session_ids))
        self.store.revoke_session("session-a", user_id)
        remaining_sessions = {row["session_id"] for row in self.store.list_user_sessions(user_id)}
        self.assertEqual(remaining_sessions, {"session-b", "session-c"})

        self.store.revoke_user_sessions(user_id)
        self.assertEqual(self.client.keys("*"), [])
