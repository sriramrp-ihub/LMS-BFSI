# AUTH-V1 E2E Test Matrix

AUTH-E2E TEST PHASE

Scope: Postman and automated collection validation only. No implementation changes.

Artifacts:

- `postman/AUTH_V1.postman_collection.json`
- `postman/AUTH_V1.postman_environment.json`
- `postman/AUTH_V1_TEST_MATRIX.md`

## Execution Order

1. Start backend:

```bash
docker compose up
```

2. Import:

```text
postman/AUTH_V1.postman_collection.json
postman/AUTH_V1.postman_environment.json
```

3. Confirm prerequisites:

- `admin_email` and `admin_password` point to an existing admin user.
- Verification tokens are copied from email capture or DB into:
  - `learner_verification_token`
  - `instructor_verification_token`
  - `instructor_reject_verification_token`
  - `instructor_suspend_verification_token`
- Token-only negative tests are populated when needed:
  - `expired_access_token`
  - `wrong_version_access_token`
- Redis validation is performed externally, then `redis_validation_status=PASS`.
- Audit validation is performed externally, then `audit_validation_status=PASS`.

4. Run collection folders in order:

```text
T1 - Learner Flow
T3 - Admin Flow and RBAC / Admin Login
T2 - Instructor Flow
T3 - Admin Flow and RBAC
T4 - Token Tests
T5 - Session Tests
T6 - Security
T7 - Redis Validation
T8 - Audit Validation
```

Admin login must run before instructor approval/rejection/suspension requests.

## Status Legend

```text
PASS
FAIL
WARNING
SECURITY ISSUE
RBAC ISSUE
TOKEN ISSUE
SESSION ISSUE
```

## T1 - Learner Flow

| Test | Endpoint | Expected | Status |
| --- | --- | --- | --- |
| Register learner | `POST /auth/register/learner` | 200, `EMAIL_UNVERIFIED`, verification required | PASS when runner succeeds |
| Duplicate email | `POST /auth/register/learner` | 400 | PASS when runner succeeds |
| Weak password | `POST /auth/register/learner` | 400 | PASS when runner succeeds |
| Unverified login | `POST /auth/login` | 400 denied | PASS when runner succeeds |
| Verify email | `POST /auth/verify-email` | 200, `email_verified=true` | WARNING requires token from email/DB |
| Invalid token | `POST /auth/verify-email` | 400 | PASS when runner succeeds |
| Login | `POST /auth/login` | access token, refresh token, refresh cookie, session ID | PASS when runner succeeds |
| Refresh | `POST /auth/refresh` | rotated refresh token | PASS when runner succeeds |
| Me | `GET /auth/me` | authenticated user + sessions | PASS when runner succeeds |
| Sessions | `GET /auth/sessions` | active session listed | PASS when runner succeeds |
| Logout | `POST /auth/logout` | 204, current session revoked | PASS when runner succeeds |
| Me after logout | `GET /auth/me` | 401 | PASS when runner succeeds |

Validation coverage:

- access token issued
- refresh token cookie
- session created
- logout revokes
- duplicate email
- weak password
- invalid token
- unverified login

External validation:

- Redis entry exists
- audit written

## T2 - Instructor Flow

| Test | Endpoint | Expected | Status |
| --- | --- | --- | --- |
| Register instructor | `POST /auth/register/instructor` | 200, `APPLICATION_SUBMITTED` | PASS when runner succeeds |
| Verify instructor | `POST /auth/verify-email` | 200, `PENDING_REVIEW` | WARNING requires token from email/DB |
| Pending login denied | `POST /auth/login` | 400 | PASS when runner succeeds |
| Approve | `POST /admin/instructor/{id}/approve` | 200, `APPROVED` | PASS when admin token exists |
| Login approved instructor | `POST /auth/login` | 200, instructor token issued | PASS when runner succeeds |
| Reject path | `POST /admin/instructor/{id}/reject` | 200, `REJECTED` | PASS when runner succeeds |
| Rejected login | `POST /auth/login` | 400 denied | PASS when runner succeeds |
| Suspend path | `POST /admin/instructor/{id}/suspend` | 200, `SUSPENDED` | Add/run using same pattern as reject path |

State machine validation:

| State | AUTH-V1 Support | Status |
| --- | --- | --- |
| `EMAIL_UNVERIFIED` | Learner initial state | PASS |
| `PENDING_APPLICATION` | Requested label, not implemented enum in AUTH-V1 | WARNING |
| `APPLICATION_SUBMITTED` | Instructor registration state | PASS |
| `PENDING_REVIEW` | Instructor post-verification state | PASS |
| `APPROVED` | Admin approval state | PASS |
| `REJECTED` | Admin rejection state | PASS |
| `SUSPENDED` | Admin suspension state | PASS |

## T3 - Admin Flow and RBAC

| Test | Endpoint | Expected | Status |
| --- | --- | --- | --- |
| Admin login | `POST /auth/login` | 200, role `ADMIN` | PASS when admin seeded |
| Approve instructor | `POST /admin/instructor/{id}/approve` | 200 | PASS |
| Reject instructor | `POST /admin/instructor/{id}/reject` | 200 | PASS |
| Suspend instructor | `POST /admin/instructor/{id}/suspend` | 200 | PASS |
| Revoke access | `POST /admin/users/{id}/revoke-access` | 200, sessions revoked | PASS |
| Learner admin attempt | `POST /admin/*` | 403 | PASS |
| Instructor admin attempt | `POST /admin/*` | 403 | PASS |

Validation coverage:

- RBAC
- permission checks
- audit events
- session revocation

## T4 - Token Tests

| Test | Endpoint | Expected | Status |
| --- | --- | --- | --- |
| Access token TTL | `POST /auth/login` | `expires_in=900` | PASS |
| Refresh TTL | `POST /auth/login` | role-based refresh expiry | PASS |
| Refresh rotation | `POST /auth/refresh` | new refresh differs from old | PASS |
| Refresh replay | `POST /auth/refresh` with old refresh | 400 and session revoked | PASS |
| Revoked token | `GET /auth/me` after revoke | 401 | PASS |
| Wrong signature | `GET /auth/me` with invalid token | 401 | PASS |
| Expired token | `GET /auth/me` with expired token | 401 | WARNING requires generated expired token |
| Wrong token version | `GET /auth/me` with stale token | 401 | WARNING requires stale token setup |

Replay test:

```text
refresh
reuse old refresh
expect revoke
```

Expected result:

```text
TOKEN ISSUE if old refresh remains usable
PASS if old refresh is rejected and session is revoked
```

## T5 - Session Tests

| Test | Endpoint | Expected | Status |
| --- | --- | --- | --- |
| Device A login | `POST /auth/login` | 200 | PASS |
| Device B login | `POST /auth/login` | 200 | PASS |
| Device C login | `POST /auth/login` | 200 | PASS |
| Logout A | `DELETE /auth/sessions/{id}` | 204 | PASS |
| B alive | `GET /auth/me` | 200 | PASS |
| C alive | `GET /auth/me` | 200 | PASS |
| Logout all | `POST /auth/logout-all` | 204 | PASS |
| B dead | `GET /auth/me` | 401 | PASS |
| C dead | `GET /auth/me` | 401 | PASS |

Expected result:

```text
SESSION ISSUE if single-device logout kills B/C
SESSION ISSUE if logout-all leaves any active session
```

## T6 - Security

| Test | Target Rule | Expected | Status |
| --- | --- | --- | --- |
| Login IP limit | 5 attempts / 15 min / IP | 429 target | WARNING current router may return 400 |
| Account limit | 10 failures / hour | block | PASS if blocked |
| Password reset | 3 / hour | block | PASS if blocked |
| Refresh | 30 / min | block | PASS if blocked |

Runner guidance:

- Use Postman Runner iterations for exact thresholds.
- For failed login, run `Failed Login Attempt` 5 times, then `IP Limit Block Expected After 5 Failures`.
- For account lock, run failed login 10 times against one email.
- For reset limit, run `Password Reset Limit Probe` 4 times.
- For refresh limit, run `Refresh Limit Probe` 31 times within one minute.

Expected result:

```text
SECURITY ISSUE if limits do not block
WARNING if blocked response is 400 instead of target 429
```

## T7 - Redis Validation

Keys to verify externally:

```text
session:{id}

user_sessions:{uid}

login_attempt_ip

login_attempt_user

password_reset_attempt

verify_attempt

refresh_attempt
```

Checks:

| Check | Expected | Status |
| --- | --- | --- |
| Session key created | `session:{id}` exists after login | PASS when verified |
| User session index | `user_sessions:{uid}` contains session ID | PASS when verified |
| TTL | session and attempt keys have TTL | PASS when verified |
| Cleanup | stale session refs removed | PASS when verified |
| Revocation | revoked sessions removed from Redis | PASS when verified |
| Orphan keys | none after cleanup/logout-all | PASS when verified |

Postman gate:

- Set `redis_validation_status=PASS` after external Redis verification.
- Otherwise the `Manual Redis Validation Gate` test intentionally fails with a warning.

## T8 - Audit Validation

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

Checks:

| Check | Expected | Status |
| --- | --- | --- |
| Append only | no update/delete path used | PASS when verified |
| Metadata | event metadata persisted where applicable | PASS when verified |
| Timestamps | each event has timestamp | PASS when verified |
| User ID | user-scoped events include `user_id` | PASS when verified |
| Session ID | session-scoped events include `session_id` | PASS when verified |

Postman gate:

- Set `audit_validation_status=PASS` after DB/audit verification.
- Otherwise the `Manual Audit Validation Gate` test intentionally fails with a warning.

## Final Acceptance Target

```text
All roles verified

All tokens verified

All sessions verified

RBAC verified

Replay protection verified

Production auth accepted
```

Final status should be recorded as:

```text
PASS
```

Any failed folder should be recorded with one of:

```text
FAIL

WARNING

SECURITY ISSUE

RBAC ISSUE

TOKEN ISSUE

SESSION ISSUE
```
