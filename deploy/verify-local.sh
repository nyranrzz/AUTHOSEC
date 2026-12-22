#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
export PGPASSFILE="${PGPASSFILE:-$HOME/.config/authosec/app.pgpass}"
systemctl is-active --quiet authosec-collector.timer
systemctl --user is-active --quiet authosec-fim.timer
AUTHOSEC_TEST_POSTGRES=1 .venv/bin/python -m pytest backend/tests -q -ra
sudo docker exec -i authosec-postgres psql -X -v ON_ERROR_STOP=1 -U postgres -d authosec < backend/tests/sql/verify_ssh_alert_storage.sql
(cd frontend && npm run build)
.venv/bin/python -m backend.tools.verify_live_fim
echo "AUTHOSEC LOCAL MVP: PASS"
