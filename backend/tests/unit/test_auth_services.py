from __future__ import annotations

import unittest

import jwt
from sqlalchemy import select

from app.core.security.jwt import create_access_token_claims, encode_access_token
from app.domain.auth.enums import AuthEventType, InstructorStatus, Role, SessionStatus
from app.models.auth import AuditLog, DeviceSession
from tests.auth_test_utils import (
    TEST_ADMIN_EMAIL,
    TEST_EMAIL,
    TEST_INSTRUCTOR_EMAIL,
    TEST_PASSWORD,
    AuthTestStack,
    build_stack,
    create_admin_user,
    extract_token,
    session_context,
)


class AuthServiceTests(unittest.TestCase):
    def setUp(self) -> None:
        self.stack: AuthTestStack = build_stack()

    def tearDown(self) -> None:
        self.stack.session.close()
        if hasattr(self.stack.engine, "dispose"):
            self.stack.engine.dispose()

    def test_learner_registration_verification_and_login(self) -> None:
        result = self.stack.auth_service.register_learner(email=TEST_EMAIL, password=TEST_PASSWORD)
        self.assertTrue(result.verification_required)
        self.assertEqual(result.user.status, InstructorStatus.EMAIL_UNVERIFIED.value)
        self.assertEqual(len(self.stack.email_adapter.messages), 1)

        with self.assertRaises(ValueError):
            self.stack.auth_service.register_learner(email=TEST_EMAIL, password=TEST_PASSWORD)

        with self.assertRaises(ValueError):
            self.stack.auth_service.register_learner(email="weak@example.com", password="weakpass")

        token = extract_token(self.stack.email_adapter, "Verification token: ")
        verified = self.stack.auth_service.verify_email(token)
        self.assertTrue(verified.email_verified)

        login_result = self.stack.auth_service.login(email=TEST_EMAIL, password=TEST_PASSWORD, context=session_context())
        self.assertIsNotNone(login_result.tokens)
        principal = self.stack.auth_service.authenticate_access_token(login_result.tokens.access_token)
        self.assertEqual(principal.user_id, str(verified.id))

    def test_instructor_lifecycle_suspend_reject_and_revoke(self) -> None:
        self.stack.auth_service.register_instructor(email=TEST_INSTRUCTOR_EMAIL, password=TEST_PASSWORD)
        verification_token = extract_token(self.stack.email_adapter, "Verification token: ")
        verified = self.stack.auth_service.verify_email(verification_token)
        self.assertEqual(verified.status, InstructorStatus.PENDING_REVIEW.value)

        admin = create_admin_user(self.stack)
        admin_login = self.stack.auth_service.login(email=TEST_ADMIN_EMAIL, password=TEST_PASSWORD, context=session_context(ip="198.51.100.20"))
        admin_principal = self.stack.auth_service.authenticate_access_token(admin_login.tokens.access_token)
        self.assertEqual(admin_principal.role, Role.ADMIN.value)

        approved = self.stack.auth_service.approve_instructor(instructor_id=str(verified.id), approved_by=str(admin.id))
        self.assertEqual(approved.status, InstructorStatus.APPROVED.value)

        instructor_login = self.stack.auth_service.login(email=TEST_INSTRUCTOR_EMAIL, password=TEST_PASSWORD, context=session_context(ip="198.51.100.30"))
        self.assertIsNotNone(instructor_login.tokens)

        suspended = self.stack.auth_service.suspend_instructor(instructor_id=str(verified.id), suspended_by=str(admin.id), reason="policy review")
        self.assertEqual(suspended.status, InstructorStatus.SUSPENDED.value)
        with self.assertRaises(PermissionError):
            self.stack.auth_service.login(email=TEST_INSTRUCTOR_EMAIL, password=TEST_PASSWORD, context=session_context(ip="198.51.100.31"))

        rejected_stack = build_stack()
        try:
            rejected_stack.auth_service.register_instructor(email="reject@example.com", password=TEST_PASSWORD)
            reject_token = extract_token(rejected_stack.email_adapter, "Verification token: ")
            rejected = rejected_stack.auth_service.verify_email(reject_token)
            admin2 = create_admin_user(rejected_stack, email="admin2@example.com")
            rejected_stack.auth_service.login(email="admin2@example.com", password=TEST_PASSWORD, context=session_context(ip="198.51.100.21"))
            rejected_result = rejected_stack.auth_service.reject_instructor(instructor_id=str(rejected.id), rejected_by=str(admin2.id), reason="missing docs")
            self.assertEqual(rejected_result.status, InstructorStatus.REJECTED.value)
        finally:
            rejected_stack.session.close()
            if hasattr(rejected_stack.engine, "dispose"):
                rejected_stack.engine.dispose()

    def test_token_rotation_and_revocation(self) -> None:
        self.stack.auth_service.register_learner(email=TEST_EMAIL, password=TEST_PASSWORD)
        token = extract_token(self.stack.email_adapter, "Verification token: ")
        self.stack.auth_service.verify_email(token)
        login_result = self.stack.auth_service.login(email=TEST_EMAIL, password=TEST_PASSWORD, context=session_context())
        self.assertIsNotNone(login_result.tokens)

        first_access_token = login_result.tokens.access_token
        first_refresh_token = login_result.tokens.refresh_token
        session_id = str(login_result.tokens.session_id)

        refreshed = self.stack.auth_service.refresh(refresh_token=first_refresh_token, session_id=session_id)
        self.assertNotEqual(refreshed.tokens.refresh_token, first_refresh_token)

        with self.assertRaises(ValueError):
            self.stack.auth_service.refresh(refresh_token=first_refresh_token, session_id=session_id)

        header, payload, signature = first_access_token.split(".")
        tampered_signature = ("A" if signature[0] != "A" else "B") + signature[1:]
        tampered = f"{header}.{payload}.{tampered_signature}"
        with self.assertRaises(jwt.InvalidSignatureError):
            self.stack.token_service.decode_access_token(tampered)

        with self.assertRaises(PermissionError):
            self.stack.auth_service.authenticate_access_token(refreshed.tokens.access_token)

    def test_expired_token_invalid_signature_wrong_version_and_revoked_session(self) -> None:
        self.stack.auth_service.register_learner(email=TEST_EMAIL, password=TEST_PASSWORD)
        token = extract_token(self.stack.email_adapter, "Verification token: ")
        user = self.stack.auth_service.verify_email(token)
        login_result = self.stack.auth_service.login(email=TEST_EMAIL, password=TEST_PASSWORD, context=session_context())
        session_id = str(login_result.tokens.session_id)

        expired_claims = create_access_token_claims(
            user_id=str(user.id),
            role=Role.LEARNER.value,
            session_id=session_id,
            token_version=user.token_version,
            ttl_minutes=-1,
        )
        expired_token = encode_access_token(expired_claims, self.stack.token_service.key_pair)
        with self.assertRaises(jwt.ExpiredSignatureError):
            self.stack.auth_service.authenticate_access_token(expired_token)

        db_user = self.stack.repository.get_user_by_id(str(user.id))
        db_user.token_version += 1
        self.stack.session.commit()
        with self.assertRaises(PermissionError):
            self.stack.auth_service.authenticate_access_token(login_result.tokens.access_token)

        second_login = self.stack.auth_service.login(email=TEST_EMAIL, password=TEST_PASSWORD, context=session_context(device_label="second", device_hash="second-device"))
        principal = self.stack.auth_service.authenticate_access_token(second_login.tokens.access_token)
        self.stack.auth_service.logout(principal=principal)
        with self.assertRaises(PermissionError):
            self.stack.auth_service.authenticate_access_token(second_login.tokens.access_token)

    def test_multi_device_logout_all_password_reset_and_admin_revoke(self) -> None:
        self.stack.auth_service.register_learner(email=TEST_EMAIL, password=TEST_PASSWORD)
        token = extract_token(self.stack.email_adapter, "Verification token: ")
        user = self.stack.auth_service.verify_email(token)

        login_a = self.stack.auth_service.login(email=TEST_EMAIL, password=TEST_PASSWORD, context=session_context(device_label="A", device_hash="device-A", ip="203.0.113.1"))
        login_b = self.stack.auth_service.login(email=TEST_EMAIL, password=TEST_PASSWORD, context=session_context(device_label="B", device_hash="device-B", ip="203.0.113.2"))
        login_c = self.stack.auth_service.login(email=TEST_EMAIL, password=TEST_PASSWORD, context=session_context(device_label="C", device_hash="device-C", ip="203.0.113.3"))

        principal_a = self.stack.auth_service.authenticate_access_token(login_a.tokens.access_token)
        self.stack.auth_service.logout(principal=principal_a)
        session_a = self.stack.repository.get_device_session(str(login_a.tokens.session_id))
        session_b = self.stack.repository.get_device_session(str(login_b.tokens.session_id))
        session_c = self.stack.repository.get_device_session(str(login_c.tokens.session_id))
        self.assertEqual(session_a.status, SessionStatus.REVOKED.value)
        self.assertIsNotNone(session_a.revoked_at)
        self.assertIsNotNone(session_a.last_active)
        self.assertEqual(session_b.status, SessionStatus.ACTIVE.value)
        self.assertEqual(session_c.status, SessionStatus.ACTIVE.value)

        principal_b = self.stack.auth_service.authenticate_access_token(login_b.tokens.access_token)
        self.stack.auth_service.logout_all(principal=principal_b)
        statuses = {row.session_id: row.status for row in self.stack.session.scalars(select(DeviceSession)).all()}
        self.assertTrue(all(status == SessionStatus.REVOKED.value for status in statuses.values()))

        reset_login = self.stack.auth_service.login(email=TEST_EMAIL, password=TEST_PASSWORD, context=session_context(device_label="reset", device_hash="reset-device"))
        self.stack.auth_service.request_password_reset(TEST_EMAIL)
        reset_token = extract_token(self.stack.email_adapter, "Reset token: ")
        self.stack.auth_service.reset_password(reset_token, "NewStrongPass1!")
        reset_session = self.stack.repository.get_device_session(str(reset_login.tokens.session_id))
        self.assertEqual(reset_session.status, SessionStatus.REVOKED.value)
        with self.assertRaises(PermissionError):
            self.stack.auth_service.authenticate_access_token(reset_login.tokens.access_token)

        admin = create_admin_user(self.stack)
        fresh_login = self.stack.auth_service.login(email=TEST_EMAIL, password="NewStrongPass1!", context=session_context(device_label="fresh", device_hash="fresh-device"))
        self.stack.auth_service.revoke_access(user_id=str(user.id), revoked_by=str(admin.id), reason="manual admin revoke")
        fresh_session = self.stack.repository.get_device_session(str(fresh_login.tokens.session_id))
        self.assertEqual(fresh_session.status, SessionStatus.REVOKED.value)
        with self.assertRaises(PermissionError):
            self.stack.auth_service.authenticate_access_token(fresh_login.tokens.access_token)

    def test_audit_events_include_expected_names(self) -> None:
        self.stack.auth_service.register_learner(email=TEST_EMAIL, password=TEST_PASSWORD)
        learner_token = extract_token(self.stack.email_adapter, "Verification token: ")
        self.stack.auth_service.verify_email(learner_token)
        with self.assertRaises(PermissionError):
            self.stack.auth_service.login(email=TEST_EMAIL, password="wrong-password", context=session_context(ip="203.0.113.99"))
        learner_login = self.stack.auth_service.login(email=TEST_EMAIL, password=TEST_PASSWORD, context=session_context())
        learner_principal = self.stack.auth_service.authenticate_access_token(learner_login.tokens.access_token)
        self.stack.auth_service.logout(principal=learner_principal)

        self.stack.auth_service.register_instructor(email=TEST_INSTRUCTOR_EMAIL, password=TEST_PASSWORD)
        instructor_token = extract_token(self.stack.email_adapter, "Verification token: ")
        instructor = self.stack.auth_service.verify_email(instructor_token)
        admin = create_admin_user(self.stack)
        self.stack.auth_service.login(email=TEST_ADMIN_EMAIL, password=TEST_PASSWORD, context=session_context(ip="198.51.100.20"))
        self.stack.auth_service.approve_instructor(instructor_id=str(instructor.id), approved_by=str(admin.id))
        self.stack.auth_service.reject_instructor(instructor_id=str(instructor.id), rejected_by=str(admin.id), reason="duplicate")
        self.stack.auth_service.suspend_instructor(instructor_id=str(instructor.id), suspended_by=str(admin.id), reason="manual review")
        self.stack.auth_service.revoke_access(user_id=str(instructor.id), revoked_by=str(admin.id), reason="security incident")

        events = {row.event_type for row in self.stack.session.scalars(select(AuditLog)).all()}
        expected = {
            AuthEventType.LOGIN_SUCCESS.value,
            AuthEventType.LOGIN_FAIL.value,
            AuthEventType.EMAIL_VERIFIED.value,
            AuthEventType.LOGOUT.value,
            AuthEventType.INSTRUCTOR_APPROVED.value,
            AuthEventType.INSTRUCTOR_REJECTED.value,
            AuthEventType.INSTRUCTOR_SUSPENDED.value,
            AuthEventType.SESSION_REVOKED.value,
        }
        self.assertTrue(expected.issubset(events))

        latest = self.stack.session.scalars(select(AuditLog).where(AuditLog.event_type == AuthEventType.INSTRUCTOR_APPROVED.value)).first()
        self.assertIsNotNone(latest)
        self.assertIn("approved_by", latest.event_metadata)

        rows = self.stack.session.scalars(select(AuditLog)).all()
        self.assertEqual(len({row.event_id for row in rows}), len(rows))
        for row in rows:
            self.assertIsNotNone(row.created_at)
            self.assertIsNotNone(row.outcome)
        self.assertFalse(hasattr(self.stack.repository, "update_audit_log"))
        self.assertFalse(hasattr(self.stack.repository, "delete_audit_log"))


class AuthSecurityLimitTests(unittest.TestCase):
    def setUp(self) -> None:
        self.stack = build_stack()

    def tearDown(self) -> None:
        self.stack.session.close()
        if hasattr(self.stack.engine, "dispose"):
            self.stack.engine.dispose()

    def test_login_password_reset_and_refresh_limits(self) -> None:
        ip = "203.0.113.50"
        user = "rate.limit@example.com"

        for _ in range(5):
            self.stack.attempt_service.record_login_failure(ip=ip, user=user)
        self.assertFalse(self.stack.attempt_service.check_login_ip(ip))
        self.assertTrue(self.stack.attempt_service.check_login_user(user))

        for _ in range(5):
            self.stack.attempt_service.record_login_failure(ip=None, user=user)
        self.assertFalse(self.stack.attempt_service.check_login_user(user))

        self.assertTrue(self.stack.attempt_service.allow_password_reset(user=user))
        self.assertTrue(self.stack.attempt_service.allow_password_reset(user=user))
        self.assertTrue(self.stack.attempt_service.allow_password_reset(user=user))
        self.assertFalse(self.stack.attempt_service.allow_password_reset(user=user))

        session_id = "session-1"
        for _ in range(30):
            self.assertTrue(self.stack.attempt_service.allow_refresh(session=session_id))
        self.assertFalse(self.stack.attempt_service.allow_refresh(session=session_id))
