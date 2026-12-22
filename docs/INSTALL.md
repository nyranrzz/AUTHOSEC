# First installation on Kali Linux

Run the commands in Bash. These steps target a fresh local installation. An existing AUTHOSEC installation can use the startup commands in the [README](../README.md). The units expect the project under `$HOME/Projects/AUTHOSEC`. Keep passwords and local service overrides outside the checkout.

## 1. Dependencies

From the project root, create a virtual environment. Use the project's base dependency file if supplied; the following packages cover the documented API, PostgreSQL, WebSocket and test components.

```bash
python3 -m venv .venv
source .venv/bin/activate
if test -f backend/requirements.txt; then
  python -m pip install -r backend/requirements.txt
elif test -f requirements.txt; then
  python -m pip install -r requirements.txt
else
  python -m pip install fastapi uvicorn 'psycopg[binary]>=3.2.4,<4' pytest httpx
fi
python -m pip install -r backend/requirements-live.txt
(cd frontend && npm ci && npm run build)
```

## 2. Local database

Use PostgreSQL 17, database `authosec`, role `authosec_app`, port `55432` on loopback, and container name `authosec-postgres`. On an empty installation, the following commands create a persistent volume and supply a generated administrator password to the container. Docker administrators can access container secrets. Run only on a trusted host.

```bash
(
  set -eu
  umask 077
  secret_dir="$HOME/.config/authosec"
  mkdir -p "$secret_dir"
  secret_file="$secret_dir/postgres-admin.password"
  if test -e "$secret_file"; then echo "Existing admin secret; inspect your installation first."; exit 1; fi
  python3 -c 'import secrets; print(secrets.token_hex(32))' > "$secret_file"
  sudo docker volume create authosec-pgdata
  sudo docker run -d --name authosec-postgres --restart unless-stopped \
    -p 127.0.0.1:55432:5432 -v authosec-pgdata:/var/lib/postgresql/data \
    --mount "type=bind,source=$secret_file,target=/run/secrets/postgres-admin,readonly" \
    -e POSTGRES_PASSWORD_FILE=/run/secrets/postgres-admin \
    -e POSTGRES_DB=authosec postgres:17
)
sudo docker exec authosec-postgres pg_isready -h 127.0.0.1 -U postgres -d authosec
```

Wait for the database to accept connections. Create the application role if it does not already exist, then use the interactive password prompt to assign a strong unique password. This prompt avoids putting the password in the SQL command or shell history.

```bash
sudo docker exec -it authosec-postgres psql -X -U postgres -d authosec
```

```sql
SELECT 'CREATE ROLE authosec_app LOGIN' WHERE NOT EXISTS
  (SELECT 1 FROM pg_roles WHERE rolname = 'authosec_app') \gexec
\password authosec_app
\q
```

Create `$HOME/.config/authosec/app.pgpass` locally with mode `0600`. Its single line is `127.0.0.1:55432:authosec:authosec_app:YOUR_LOCAL_APP_PASSWORD`; enter the same password as above. In a pgpass field, escape a colon or backslash with a backslash.

```bash
umask 077
touch "$HOME/.config/authosec/app.pgpass"
chmod 600 "$HOME/.config/authosec/app.pgpass"
nano "$HOME/.config/authosec/app.pgpass"
export PGPASSFILE="$HOME/.config/authosec/app.pgpass"
```

## 3. Schema and collectors

Review the numbered migrations in `backend/sql/` before applying them. The initial migrations establish SSH events, collector positions, alerts and evidence. Subsequent migrations install detection, live notification and file integrity history. Run these commands against a **new database**. If any migration requires a psql variable or fails, stop and inspect its header or error before continuing.

```bash
(
  set -eu
  shopt -s nullglob
  migrations=(backend/sql/[0-9][0-9][0-9]_*.sql)
  for number in 001 002 003 004 005 006 007; do
    files=(backend/sql/"$number"_*.sql)
    test "${#files[@]}" -eq 1 || { echo "Missing or ambiguous migration: $number"; exit 1; }
  done
  for sql in "${migrations[@]}"; do
    sudo docker exec -i authosec-postgres psql -X -v ON_ERROR_STOP=1 -U postgres -d authosec < "$sql"
  done
)
```

For the SSH collector, install the reviewed system service and timer for the local account that owns this checkout. Configure its working directory, virtual environment, password-file path and permission to read the system journal. Check these **locally rendered units** before enabling them. Start the timer and confirm the service run succeeds.

```bash
unit_dir=$(mktemp -d)
cp deploy/systemd/authosec-collector.service "$unit_dir/"
nano "$unit_dir/authosec-collector.service"
# Replace @SERVICE_USER@, @PROJECT_ROOT@ and @PGPASSFILE@ with local values.
# Verify User, ExecStart, WorkingDirectory, PGPASSFILE and journal access.
if grep -Eq '@(SERVICE_USER|PROJECT_ROOT|PGPASSFILE)@' "$unit_dir/authosec-collector.service"; then
  echo "Complete the unit template before installing it."
else
  sudo install -m 0644 "$unit_dir/authosec-collector.service" /etc/systemd/system/ &&
  sudo install -m 0644 deploy/systemd/authosec-collector.timer /etc/systemd/system/ &&
  sudo systemctl daemon-reload &&
  sudo systemctl enable --now authosec-collector.timer &&
  sudo systemctl start authosec-collector.service &&
  systemctl show authosec-collector.service -p Result -p ExecMainStatus
fi
```

For file integrity, use the repository's per-user installer in your own account.

```bash
bash deploy/systemd/user/install-fim.sh
systemctl --user is-active authosec-fim.timer
```

## 4. Start and verify

Start FastAPI and Vite using the two terminal commands in the [README](../README.md). Run `bash deploy/verify-local.sh` with both services running. The file timer can take a scan cycle to deliver the final marker. For routine use and backups, see the [operator guide](OPERATOR-GUIDE.md).

## Optional isolated database check

After installing dependencies, run `bash deploy/verify-clean.sh` from the project
root. It creates a temporary PostgreSQL 17 container, maps a random loopback
port, applies migrations 001–007, verifies the application login and runs the
SSH storage fixture and Python tests. It uses sudo for Docker if needed.
The container and its temporary database are removed on exit.

The script sets `AUTHOSEC_DB_PORT` only for the test process. The normal port
is 55432. Do not export test settings into your systemd services. This check
does not install services or monitor the live system journal.
