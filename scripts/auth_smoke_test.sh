#!/usr/bin/env bash

set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT_DIR"

BASE_URL="${BASE_URL:-http://localhost:8000}"
DB_NAME="${POSTGRES_DB:-bfsi_lms}"
DB_USER="${POSTGRES_USER:-bfsi}"
PASSWORD="${TEST_PASSWORD:-StrongPass123!}"
RUN_ID="$(date +%s)"
LEARNER_EMAIL="smoke-learner-${RUN_ID}@example.com"
INSTRUCTOR_EMAIL="smoke-instructor-${RUN_ID}@example.com"
REJECT_EMAIL="smoke-reject-${RUN_ID}@example.com"
ADMIN_EMAIL="smoke-admin-${RUN_ID}@example.com"

curl_get() {
  local path="$1"
  shift
  curl -sS -X GET "$BASE_URL$path" "$@"
}

curl_post_json() {
  local path="$1"
  local data="$2"
  shift 2
  curl -sS -X POST "$BASE_URL$path" -H 'Content-Type: application/json' "$@" -d "$data"
}

psql_query() {
  docker compose exec -T postgres psql -U "$DB_USER" -d "$DB_NAME" -Atqc "$1"
}

psql_exec() {
  docker compose exec -T postgres psql -U "$DB_USER" -d "$DB_NAME" -v ON_ERROR_STOP=1 -c "$1"
}

generate_uuid() {
  python3 - <<'PY'
import uuid
print(uuid.uuid4())
PY
}

generate_password_hash() {
  local password="$1"
  docker compose exec -T backend python - "$password" <<'PY'
import bcrypt
import sys

password = sys.argv[1].encode("utf-8")
print(bcrypt.hashpw(password, bcrypt.gensalt()).decode("utf-8"))
PY
}

extract_json_field() {
  local field_path="$1"
  python3 - "$field_path" <<'PY'
import json
import sys

path = sys.argv[1].split('.')
payload = json.load(sys.stdin)
value = payload
for part in path:
    value = value[part]
print(value)
PY
}

echo "Registering learner: $LEARNER_EMAIL"
register_response="$(curl_post_json /auth/register/learner '{"email":"'"$LEARNER_EMAIL"'","password":"'"$PASSWORD"'"}')"
printf '%s\n' "$register_response"

echo
echo "User row after registration:"
psql_query "select email, role, status, email_verified from users where email = '$LEARNER_EMAIL';"

echo
echo "Marking learner verified in Postgres so login can succeed"
psql_exec "update users set email_verified = true where email = '$LEARNER_EMAIL';"

echo
echo "Logging in learner"
login_response="$(curl_post_json /auth/login '{"email":"'"$LEARNER_EMAIL"'","password":"'"$PASSWORD"'"}' \
  -H 'X-Forwarded-For: 127.0.0.1' \
  -H 'X-Device-Label: smoke-laptop' \
  -H 'X-Device-Hash: smoke-device-1' \
  -H 'User-Agent: curl-smoke')"
printf '%s\n' "$login_response"

ACCESS_TOKEN="$(printf '%s' "$login_response" | python3 -c 'import json,sys; print(json.load(sys.stdin)["tokens"]["access_token"])')"
REFRESH_TOKEN="$(printf '%s' "$login_response" | python3 -c 'import json,sys; print(json.load(sys.stdin)["tokens"]["refresh_token"])')"
SESSION_ID="$(printf '%s' "$login_response" | python3 -c 'import json,sys; print(json.load(sys.stdin)["tokens"]["session_id"])')"

echo
echo "auth/me"
curl_get /auth/me -H "Authorization: Bearer $ACCESS_TOKEN"
echo

echo "auth/sessions"
curl_get /auth/sessions -H "Authorization: Bearer $ACCESS_TOKEN"
echo

echo "Refreshing tokens"
refresh_response="$(curl_post_json /auth/refresh '{"refresh_token":"'"$REFRESH_TOKEN"'","session_id":"'"$SESSION_ID"'"}')"
printf '%s\n' "$refresh_response"

echo
echo "Logging out learner"
curl_post_json /auth/logout '{"session_id":"'"$SESSION_ID"'"}' -H "Authorization: Bearer $ACCESS_TOKEN"
echo

echo "Rows after learner flow"
psql_query "select email, role, status, email_verified, token_version from users where email = '$LEARNER_EMAIL';"
psql_query "select session_id, user_id, device_label, device_hash, status, created_at, revoked_at from device_sessions order by created_at desc limit 5;"
psql_query "select event_type, outcome, user_id, session_id, ip, user_agent, created_at from audit_logs order by created_at desc limit 10;"

echo
echo "Requesting a password reset token row"
curl_post_json /auth/request-reset '{"email":"'"$LEARNER_EMAIL"'"}'
echo
psql_query "select user_id, expires_at, used_at, created_at from password_reset_tokens order by created_at desc limit 5;"

echo
echo "Seeding admin user for admin routes"
ADMIN_ID="$(generate_uuid)"
ADMIN_PASSWORD_HASH="$(generate_password_hash "$PASSWORD")"
psql_exec "insert into users (id, email, password_hash, role, status, token_version, email_verified, created_at, updated_at) values ('$ADMIN_ID', '$ADMIN_EMAIL', '$ADMIN_PASSWORD_HASH', 'ADMIN', 'EMAIL_UNVERIFIED', 1, false, now(), now()) on conflict (email) do update set password_hash = excluded.password_hash, role = excluded.role, status = excluded.status, token_version = excluded.token_version, email_verified = excluded.email_verified, updated_at = now();"

echo
echo "Admin login"
admin_login_response="$(curl_post_json /auth/login '{"email":"'"$ADMIN_EMAIL"'","password":"'"$PASSWORD"'"}' \
  -H 'X-Forwarded-For: 127.0.0.1' \
  -H 'X-Device-Label: smoke-admin' \
  -H 'X-Device-Hash: smoke-admin-device' \
  -H 'User-Agent: curl-smoke')"
printf '%s\n' "$admin_login_response"

ADMIN_ACCESS_TOKEN="$(printf '%s' "$admin_login_response" | python3 -c 'import json,sys; print(json.load(sys.stdin)["tokens"]["access_token"])')"

echo
echo "Registering instructor: $INSTRUCTOR_EMAIL"
instructor_register_response="$(curl_post_json /auth/register/instructor '{"email":"'"$INSTRUCTOR_EMAIL"'","password":"'"$PASSWORD"'"}')"
printf '%s\n' "$instructor_register_response"

INSTRUCTOR_ID="$(printf '%s' "$instructor_register_response" | python3 -c 'import json,sys; print(json.load(sys.stdin)["user"]["id"])')"

echo
echo "Verifying instructor in Postgres so the approval path can run"
psql_exec "update users set email_verified = true where email = '$INSTRUCTOR_EMAIL';"

echo
echo "Instructor login should fail before approval"
curl_post_json /auth/login '{"email":"'"$INSTRUCTOR_EMAIL"'","password":"'"$PASSWORD"'"}' \
  -H 'X-Forwarded-For: 127.0.0.1' \
  -H 'X-Device-Label: smoke-instructor' \
  -H 'X-Device-Hash: smoke-instructor-device' \
  -H 'User-Agent: curl-smoke'
echo

echo "Approving instructor through admin endpoint"
curl_post_json "/admin/instructor/$INSTRUCTOR_ID/approve" '{"reason":"smoke-test approval"}' -H "Authorization: Bearer $ADMIN_ACCESS_TOKEN"
echo

echo "Instructor login after approval"
instructor_login_response="$(curl_post_json /auth/login '{"email":"'"$INSTRUCTOR_EMAIL"'","password":"'"$PASSWORD"'"}' \
  -H 'X-Forwarded-For: 127.0.0.1' \
  -H 'X-Device-Label: smoke-instructor' \
  -H 'X-Device-Hash: smoke-instructor-device' \
  -H 'User-Agent: curl-smoke')"
printf '%s\n' "$instructor_login_response"

INSTRUCTOR_ACCESS_TOKEN="$(printf '%s' "$instructor_login_response" | python3 -c 'import json,sys; print(json.load(sys.stdin)["tokens"]["access_token"])')"

echo
echo "Suspending instructor through admin endpoint"
curl_post_json "/admin/instructor/$INSTRUCTOR_ID/suspend" '{"reason":"smoke-test suspension"}' -H "Authorization: Bearer $ADMIN_ACCESS_TOKEN"
echo

echo "Re-registering another instructor to test reject"
REJECT_REGISTER_RESPONSE="$(curl_post_json /auth/register/instructor '{"email":"'"$REJECT_EMAIL"'","password":"'"$PASSWORD"'"}')"
printf '%s\n' "$REJECT_REGISTER_RESPONSE"
REJECT_ID="$(printf '%s' "$REJECT_REGISTER_RESPONSE" | python3 -c 'import json,sys; print(json.load(sys.stdin)["user"]["id"])')"
psql_exec "update users set email_verified = true where email = '$REJECT_EMAIL';"
echo
echo "Rejecting second instructor"
curl_post_json "/admin/instructor/$REJECT_ID/reject" '{"reason":"smoke-test rejection"}' -H "Authorization: Bearer $ADMIN_ACCESS_TOKEN"
echo

echo "Revoking access for the first instructor"
curl_post_json "/admin/users/$INSTRUCTOR_ID/revoke-access" '{"reason":"smoke-test revoke"}' -H "Authorization: Bearer $ADMIN_ACCESS_TOKEN"
echo

echo "Final rows"
psql_query "select email, role, status, email_verified, token_version from users where email in ('$LEARNER_EMAIL', '$INSTRUCTOR_EMAIL', '$REJECT_EMAIL', '$ADMIN_EMAIL') order by email;"
psql_query "select event_type, outcome, user_id, session_id, created_at from audit_logs order by created_at desc limit 20;"

echo
echo "Smoke test complete"