#!/usr/bin/env bash
# Create a private logical backup and test it by restoring into a fresh database.
set -euo pipefail
umask 077
backup_dir="${XDG_STATE_HOME:-$HOME/.local/state}/authosec/backups"
mkdir -p "$backup_dir"
run_dir=$(mktemp -d "$backup_dir/$(date +%Y%m%d-%H%M%S)-XXXXXXXX")
archive="$run_dir/authosec.dump"
test_db="authosec_verify_${run_dir##*-}"
container=authosec-postgres
test_created=0

cleanup() {
    if (( test_created )); then
        test_created=0
        if ! sudo docker exec "$container" dropdb -U postgres "$test_db"; then
            echo "Could not remove the test database: $test_db" >&2
            return 1
        fi
    fi
}
trap 'cleanup || exit 1' EXIT
trap 'exit 130' INT
trap 'exit 143' TERM

sudo docker exec "$container" pg_dump -U postgres -d authosec --format=custom > "$archive.partial"
sudo docker exec "$container" createdb -U postgres --template=template0 "$test_db"
test_created=1
sudo docker exec -i "$container" pg_restore -U postgres -d "$test_db" --single-transaction < "$archive.partial"
sudo docker exec -i "$container" psql -X -v ON_ERROR_STOP=1 -U postgres -d "$test_db" <<'SQL'
DO $$
BEGIN
    IF NOT EXISTS (
        SELECT a.id
        FROM public.ssh_alerts a
        JOIN public.ssh_alert_evidence l ON l.alert_id = a.id
        JOIN public.ssh_events e ON e.journal_cursor = l.event_cursor
        WHERE a.rule_id = 'ssh.failed_login_burst.v1'
        GROUP BY a.id
        HAVING count(DISTINCT e.journal_cursor) = 5 AND count(DISTINCT l.position) = 5
    ) THEN
        RAISE EXCEPTION 'Restored database has no SSH alert with five evidence records.';
    END IF;
    IF NOT EXISTS (SELECT 1 FROM public.fim_events WHERE kind = 'ADDED') THEN
        RAISE EXCEPTION 'Restored database has no ADDED file event.';
    END IF;
END $$;
SQL
cleanup
mv "$archive.partial" "$archive"
printf 'AUTHOSEC BACKUP RESTORE: PASS\n%s\n' "$archive"
