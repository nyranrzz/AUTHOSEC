# AUTHOSEC

**Created by Nuran.** AUTHOSEC helps a Linux operator investigate repeated failed SSH logins and changes to regular files in a watched directory. The current application runs on a single local host.

## Use the console

1. Open the local Vite dashboard on port 5173. **Connected** means the WebSocket notification channel is ready.
2. Open an ID under **SSH alerts** to see the host, rule, trigger time and ordered evidence. Times are shown in UTC.
3. Choose **Download CSV** for evidence rows, or **Print / PDF** for the selected alert's report.
4. Under **File integrity**, choose an event type to filter the history. Use the pagination controls for older rows. Live notifications preserve the current filter.
5. Open **Documentation** in the header for the rule description, event definitions and project authorship.

## Data flow

The SSH collector reads the system journal. PostgreSQL persists eligible events and evaluates the failed-login burst rule by host and source IP. A burst of five failures in 60 seconds can produce an alert with five evidence rows. The FIM user timer compares regular files against a SHA-256 baseline. It records changes and restorations, checking again roughly 30 seconds after each completed scan. This periodic sampling can miss changes reverted between scans.

Committed events notify the FastAPI backend. The WebSocket signals the browser to load fresh rows from the REST API. The dashboard supports investigation; response decisions remain with the operator.

## Start an existing local installation

Run the following commands from the project root. Start the database and backend in the first terminal.

```bash
sudo docker start authosec-postgres
export PGPASSFILE="$HOME/.config/authosec/app.pgpass"
AUTHOSEC_EVENT_SOURCE=postgres .venv/bin/python -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000
```

In the second terminal, run the frontend.

```bash
cd frontend
npm ci
npm run dev
```

Use the existing local acceptance script from the project root while both services are running.

```bash
bash deploy/verify-local.sh
```

For missing records, inspect the SSH collector with `systemctl status authosec-collector.timer` and the file monitor with `systemctl --user status authosec-fim.timer`. For the verified database backup procedure, run `bash deploy/backup-verified.sh`.

## Visual identity

The split A mark uses two angled strokes and a crossbar. The dark ink background (#101613) separates the shell from its data panels. Signal lime (#B8F56A) highlights the active monitor and investigation links, mint (#71D8B1) identifies monitoring features, and amber (#EDC278) distinguishes modifications. Event names and connection text accompany the colors. The wire sculpture is a static illustration generated with Three.js; it carries no event data.

Lucide supplies interface icons. Manrope and IBM Plex Mono are served from the local frontend bundle. The standalone mark is in `frontend/public/authosec-mark.svg`.

## Preparing a future public release

Review the exact files and Git history intended for publication. Use synthetic fixtures and screenshots. Keep credentials, password files, environment files with secrets, database dumps, real journal exports and host-specific baselines private. Replace machine-specific settings with documented configuration placeholders where needed. Rotate any credentials previously committed or exposed. Choose a project license and review third-party notices before distributing a public release. The local console's existing access model requires a separate review before exposing it to a network.
