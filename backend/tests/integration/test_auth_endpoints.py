from __future__ import annotations

import unittest

from app.api.v1.auth.dependencies import get_auth_service, get_settings
from app.domain.auth.enums import InstructorStatus
from tests.auth_test_utils import (
    TEST_ADMIN_EMAIL,
    TEST_EMAIL,
    TEST_INSTRUCTOR_EMAIL,
    TEST_PASSWORD,
    AuthTestStack,
    auth_client,
    build_stack,
    create_admin_user,
    extract_token,
    session_context,
)


class AuthEndpointTests(unittest.TestCase):
    def setUp(self) -> None:
        self.stack: AuthTestStack = build_stack()

    def tearDown(self) -> None:
        self.stack.session.close()
        if hasattr(self.stack.engine, "dispose"):
            self.stack.engine.dispose()

    def test_registration_login_refresh_logout_and_sessions(self) -> None:
        with auth_client(self.stack) as client:
            invalid = client.post("/auth/register/learner", json={"email": "not-an-email", "password": TEST_PASSWORD})
            self.assertEqual(invalid.status_code, 422)

            weak = client.post("/auth/register/learner", json={"email": TEST_EMAIL, "password": "weakpass"})
            self.assertEqual(weak.status_code, 400)

            register = client.post("/auth/register/learner", json={"email": TEST_EMAIL, "password": TEST_PASSWORD})
            self.assertEqual(register.status_code, 200)
            self.assertTrue(register.json()["verification_required"])

            duplicate = client.post("/auth/register/learner", json={"email": TEST_EMAIL, "password": TEST_PASSWORD})
            self.assertEqual(duplicate.status_code, 400)

            verification_token = extract_token(self.stack.email_adapter, "Verification token: ")
            verify = client.post("/auth/verify-email", json={"token": verification_token})
            self.assertEqual(verify.status_code, 200)
            self.assertFalse(verify.json()["verification_required"])

            login = client.post("/auth/login", json={"email": TEST_EMAIL, "password": TEST_PASSWORD, "ip": "203.0.113.10", "user_agent": "pytest-client"})
            self.assertEqual(login.status_code, 200)
            login_payload = login.json()
            self.assertIsNotNone(login_payload["tokens"])
            access_token = login_payload["tokens"]["access_token"]
            refresh_token = login_payload["tokens"]["refresh_token"]
            session_id = login_payload["tokens"]["session_id"]

            refresh = client.post("/auth/refresh", json={"refresh_token": refresh_token, "session_id": session_id})
            self.assertEqual(refresh.status_code, 200)
            self.assertNotEqual(refresh.json()["tokens"]["refresh_token"], refresh_token)

            sessions = client.get("/auth/sessions", headers={"Authorization": f"Bearer {access_token}"})
            self.assertEqual(sessions.status_code, 200)
            self.assertGreaterEqual(len(sessions.json()["sessions"]), 1)

            logout = client.post("/auth/logout", headers={"Authorization": f"Bearer {access_token}"}, json={"session_id": session_id})
            self.assertEqual(logout.status_code, 204)

            me_after_logout = client.get("/auth/me", headers={"Authorization": f"Bearer {access_token}"})
            self.assertEqual(me_after_logout.status_code, 401)

    def test_instructor_admin_approve_suspend_reject_and_revoke(self) -> None:
        with auth_client(self.stack) as client:
            register = client.post("/auth/register/instructor", json={"email": TEST_INSTRUCTOR_EMAIL, "password": TEST_PASSWORD})
            self.assertEqual(register.status_code, 200)
            verification_token = extract_token(self.stack.email_adapter, "Verification token: ")
            verify = client.post("/auth/verify-email", json={"token": verification_token})
            self.assertEqual(verify.status_code, 200)
            self.assertEqual(verify.json()["user"]["status"], InstructorStatus.PENDING_REVIEW.value)

            admin = create_admin_user(self.stack)
            admin_login = client.post("/auth/login", json={"email": TEST_ADMIN_EMAIL, "password": TEST_PASSWORD, "ip": "198.51.100.20", "user_agent": "pytest-admin"})
            self.assertEqual(admin_login.status_code, 200)
            admin_access_token = admin_login.json()["tokens"]["access_token"]

            approve = client.post(f"/admin/instructor/{verify.json()['user']['id']}/approve", headers={"Authorization": f"Bearer {admin_access_token}"}, json={"reason": "complete profile"})
            self.assertEqual(approve.status_code, 200)
            self.assertEqual(approve.json()["status"], InstructorStatus.APPROVED.value)

            instructor_login = client.post("/auth/login", json={"email": TEST_INSTRUCTOR_EMAIL, "password": TEST_PASSWORD, "ip": "198.51.100.21", "user_agent": "pytest-instructor"})
            self.assertEqual(instructor_login.status_code, 200)
            instructor_access_token = instructor_login.json()["tokens"]["access_token"]
            instructor_session_id = instructor_login.json()["tokens"]["session_id"]

            suspend = client.post(f"/admin/instructor/{verify.json()['user']['id']}/suspend", headers={"Authorization": f"Bearer {admin_access_token}"}, json={"reason": "manual review"})
            self.assertEqual(suspend.status_code, 200)
            self.assertEqual(suspend.json()["status"], InstructorStatus.SUSPENDED.value)

            revoked = client.post(f"/admin/users/{verify.json()['user']['id']}/revoke-access", headers={"Authorization": f"Bearer {admin_access_token}"}, json={"reason": "security incident"})
            self.assertEqual(revoked.status_code, 200)

            blocked_login = client.post("/auth/login", json={"email": TEST_INSTRUCTOR_EMAIL, "password": TEST_PASSWORD, "ip": "198.51.100.22", "user_agent": "pytest-instructor"})
            self.assertEqual(blocked_login.status_code, 400)

            reject_email = "reject-endpoint@example.com"
            register_reject = client.post("/auth/register/instructor", json={"email": reject_email, "password": TEST_PASSWORD})
            self.assertEqual(register_reject.status_code, 200)
            reject_token = extract_token(self.stack.email_adapter, "Verification token: ")
            client.post("/auth/verify-email", json={"token": reject_token})
            reject = client.post(f"/admin/instructor/{register_reject.json()['user']['id']}/reject", headers={"Authorization": f"Bearer {admin_access_token}"}, json={"reason": "missing docs"})
            self.assertEqual(reject.status_code, 200)
            self.assertEqual(reject.json()["status"], InstructorStatus.REJECTED.value)

            after_revoke_me = client.get("/auth/me", headers={"Authorization": f"Bearer {instructor_access_token}"})
            self.assertEqual(after_revoke_me.status_code, 401)
