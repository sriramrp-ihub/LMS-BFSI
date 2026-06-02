# AUTH-V1 Freeze

## Section 1 - Overview

AUTH-V1

STATUS:
LOCKED

PRODUCTION READY

NO CHANGES WITHOUT RFC

AUTH-V1 is the frozen authentication foundation for the BFSI AI LMS platform. It covers user identity, session lifecycle, token issuance, instructor approval state, auditability, and brute-force protection.

Included capabilities:

- RS256 Access Token: 15 min
- Opaque Refresh Token: HttpOnly
- Learner refresh lifetime: 7d
- Instructor refresh lifetime: 3d
- Admin refresh lifetime: 12h
- Redis Sessions
- Token Versioning
- Device Sessions
- RBAC + Permission Table
- Audit Logs + MinIO Archive
- Brute Force + Login Attempt Tracking
- Instructor State Machine
- Email Verification
- Password Reset
- Config Driven TTL
- Session Revocation
- Logout All Devices

## Section 2 - Architecture

Primary flow:

```text
Frontend
      ↓
Register
      ↓
Login
      ↓
Access Token
      ↓
Refresh Token
      ↓
Redis Session
      ↓
Audit
```

Components:

- `auth_service`: top-level orchestration for registration, login, refresh, logout, revocation, instructor decisions, and password reset.
- `token_service`: RS256 access-token issuance/validation and opaque refresh-token generation.
- `session_service`: device-session creation, Redis sync, revocation, and logout-all handling.
- `permission_service`: role and admin checks.
- `audit_service`: append-only auth event recording.
- `attempt_service`: Redis-backed login, reset, verification, and refresh attempt tracking.
- `email_verification_service`: verification token issue, resend, and verify flow.
- `password_reset_service`: reset token issue and password update flow.

## Section 3 - User Flows

Learner:

```text
register
verify
login
refresh
logout
```

Instructor:

```text
register
verify
submit
pending
approve
login
reject
suspend
```

Admin:

```text
internal create
login
approve
reject
revoke
logout
```

Additional frozen flows:

- Logout all devices revokes every active device session for the user and increments token version.
- Session revoke invalidates a selected device session.
- Password reset validates reset token, updates password, increments token version, and revokes sessions.
- Refresh rotation replaces the stored refresh hash and makes the previous refresh token unusable.

## Section 4 - Redis Design

Keys:

```text
session:{session_id}

user_sessions:{user_id}

login_attempt_ip:{ip}

login_attempt_user:{user}

password_reset_attempt:{user}

verify_attempt:{user}

refresh_attempt:{session}
```

Redis rules:

- TTL is applied to session keys and attempt counters.
- Cleanup removes stale session references from `user_sessions:{user_id}`.
- Rotation updates session refresh material and keeps the session cache current.
- Revocation deletes `session:{session_id}` and removes the ID from `user_sessions:{user_id}`.
- Logout-all deletes all session keys for the user and clears the user-session index.

## Section 5 - Security

Security controls:

- RS256 signed access tokens.
- Refresh replay protection.
- Token versioning for broad invalidation.
- Session revoke for per-device invalidation.
- Rate limiting.
- Attempt tracking.
- Password policy.
- Email verification.
- Refresh rotation.

Rate-limit rules:

```text
Login:
5 attempts / 15 min / IP

Account:
10 failures / hour

Reset:
3 / hour

Refresh:
30 / min
```

Threats and mitigations:

- Replay attack: refresh tokens are opaque, hashed at rest, rotated on every refresh, and replay revokes the session.
- Session hijack: device sessions are tracked server-side and can be revoked individually or globally.
- Token reuse: access tokens carry `token_version`; password reset, logout-all, suspend, and admin revoke invalidate older versions.
- Revoked session access: access-token authentication requires an active device session.
- Credential brute force: IP and account counters block repeated failures within configured windows.
- Reset abuse: password reset attempts are rate limited per user.
- Refresh abuse: refresh attempts are rate limited per session.

## Section 6 - Audit

Events:

```text
LOGIN_SUCCESS

LOGIN_FAIL

EMAIL_VERIFIED

PASSWORD_RESET

LOGOUT

LOGOUT_ALL

SESSION_REVOKED

INSTRUCTOR_APPROVED

INSTRUCTOR_REJECTED

INSTRUCTOR_SUSPENDED
```

Fields:

```text
event_id

user_id

session_id

ip

user_agent

metadata

timestamp

outcome
```

Retention:

```text
Hot:
Postgres
90d

Archive:
MinIO

Retention:
5-7 years
```

Audit logs are append only. AUTH-V1 does not expose update or delete paths for audit rows.

## Section 7 - Entities

Entities:

- `users`: identity record with email, password hash, role, status, token version, verification state, and timestamps.
- `permissions`: permission catalog.
- `role_permissions`: join table mapping roles to permissions.
- `device_sessions`: per-device session records with session ID, user ID, device metadata, refresh hash, status, `last_active`, and `revoked_at`.
- `audit_logs`: append-only auth event records linked to users where available.
- `password_reset_tokens`: hashed reset token records linked to users, with expiry and `used_at`.
- `email_verification_tokens`: hashed verification token records linked to users, with expiry and `used_at`.

Relations:

- `users` one-to-many `device_sessions`.
- `users` one-to-many `audit_logs`.
- `users` one-to-many `password_reset_tokens`.
- `users` one-to-many `email_verification_tokens`.
- `permissions` one-to-many `role_permissions`.
- `role_permissions` maps role names to permission IDs.

## Section 8 - Endpoints

Auth endpoints:

```text
POST /auth/register/learner

POST /auth/register/instructor

POST /auth/login

POST /auth/refresh

POST /auth/logout

POST /auth/logout-all

POST /auth/verify-email

POST /auth/resend-verification

POST /auth/request-reset

POST /auth/reset-password

GET /auth/me

GET /auth/sessions

DELETE /auth/sessions/{id}
```

Admin endpoints:

```text
POST /admin/instructor/{id}/approve

POST /admin/instructor/{id}/reject
```

Additional AUTH-V1 admin control:

```text
POST /admin/instructor/{id}/suspend

POST /admin/users/{id}/revoke-access
```

Examples:

```http
POST /auth/register/learner
Content-Type: application/json

{
  "email": "learner@example.com",
  "password": "StrongPass1!"
}
```

```http
POST /auth/login
Content-Type: application/json

{
  "email": "learner@example.com",
  "password": "StrongPass1!",
  "ip": "203.0.113.10",
  "user_agent": "browser"
}
```

```http
POST /auth/refresh
Content-Type: application/json

{
  "refresh_token": "opaque-refresh-token",
  "session_id": "session-id"
}
```

AUTH-V1.1 browser hardening note:

```http
POST /auth/refresh
Origin: http://localhost:3040
```

The cookie-only browser flow keeps the refresh token in an HttpOnly cookie and
does not require the frontend to store or submit refresh material in the body.
Refresh, logout, and logout-all validate the browser Origin before rotating or
clearing the server-side session state.

```http
POST /admin/instructor/{id}/approve
Authorization: Bearer <admin-access-token>
Content-Type: application/json

{
  "reason": "complete profile"
}
```

## Section 9 - Validation Results

Result:

```text
16 tests passed
```

Validated:

```text
registration

duplicate email

weak password

verification

rotation

logout

logout all

multi device

redis

audit

rate limits

revoke
```

Fixes made during AUTH-V1:

- Declared `key_pair` for the slotted token service dataclass.
- Stored audit enum values as clean event names.
- Handled SQLite/test datetime awareness for verification and reset expiry comparisons.
- Returned proper registration errors from auth endpoints.
- Returned proper `204` responses for logout endpoints.
- Fixed Redis byte session ID handling for list, cleanup, and revoke-all operations.
- Preserved other active devices during single-device logout.

## Section 10 - Freeze Scope

Frozen:

```text
Tokens

Sessions

RBAC

Audit

Revocation

Email Verification

Password Reset
```

Deferred:

```text
MFA

OIDC

Linked identities

Risk engine
```

AUTH-V1
LOCKED
PRODUCTION READY
