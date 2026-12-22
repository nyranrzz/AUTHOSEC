#!/usr/bin/env bash
# Disposable PostgreSQL 17 acceptance test. No existing database is used.
set -euo pipefail
cd "$(dirname "$0")/.."
python_bin=python3
if [[ -x .venv/bin/python ]]; then python_bin=.venv/bin/python; fi
"$python_bin" -c 'import fastapi, httpx, psycopg, pytest'
docker_cmd=(docker)
if ! docker info >/dev/null 2>&1; then
    docker_cmd=(sudo docker)
    "${docker_cmd[@]}" info >/dev/null
fi
umask 077
work=$(mktemp -d)
cid=''
cleanup() {
    if [[ -n "$cid" ]]; then "${docker_cmd[@]}" rm -fv "$cid" >/dev/null || echo "Remove test container $cid" >&2; fi
    rm -f "$work/pgpass"
    rmdir "$work"
}
trap cleanup EXIT
admin=$(openssl rand -hex 32)
app=$(openssl rand -hex 32)
cid=$("${docker_cmd[@]}" run -d --tmpfs /var/lib/postgresql/data:rw \
    -p 127.0.0.1::5432 -e POSTGRES_DB=authosec -e POSTGRES_PASSWORD="$admin" postgres:17)
port=$("${docker_cmd[@]}" port "$cid" 5432/tcp)
[[ "$port" =~ ^127\.0\.0\.1:([0-9]+)$ ]]
export AUTHOSEC_DB_PORT="${BASH_REMATCH[1]}"
export PGPASSFILE="$work/pgpass"
unset PGPASSWORD AUTHOSEC_EVENT_SOURCE
printf '127.0.0.1:%s:authosec:authosec_app:%s\n' "$AUTHOSEC_DB_PORT" "$app" > "$PGPASSFILE"
for i in {1..60}; do
    if "${docker_cmd[@]}" exec "$cid" pg_isready -h 127.0.0.1 -U postgres -d authosec >/dev/null; then break; fi
    sleep 1
done
sql() {
    "${docker_cmd[@]}" exec -i "$cid" psql -X -v ON_ERROR_STOP=1 -U postgres -d authosec
}
printf "CREATE ROLE authosec_app LOGIN PASSWORD '%s';\n" "$app" | sql
for n in 001 002 003 004 005 006 007; do
    files=(backend/sql/"$n"_*.sql)
    [[ ${#files[@]} == 1 && -f "${files[0]}" ]]
    echo "Applying ${files[0]}"
    sql < "${files[0]}"
done
"$python_bin" - <<'PY'
from backend.app.stored_alerts import open_connection
with open_connection() as db:
    user, elevated, version = db.execute(
        "SELECT current_user, rolsuper, current_setting('server_version_num')::int "
        "FROM pg_roles WHERE rolname = current_user"
    ).fetchone()
    if user != "authosec_app" or elevated or version // 10000 != 17:
        raise RuntimeError("Unexpected test connection")
    print("PASS: PostgreSQL 17 application login")
PY
sql < backend/tests/sql/verify_ssh_alert_storage.sql
AUTHOSEC_TEST_POSTGRES=1 "$python_bin" -m pytest backend/tests -q -ra
AUTHOSEC_EVENT_SOURCE=postgres timeout 45 "$python_bin" -m backend.tests.clean_stream
echo 'AUTHOSEC clean database: PASS'
