<p align="center"><img src="docs/assets/authosec.svg" width="68" height="68" alt="AUTHOSEC split A logo"></p>

# AUTHOSEC

**A local Linux security monitor for SSH login bursts and file integrity.** Created by Nuran.

AUTHOSEC helps you answer two questions about a Linux host: *Which sign-in attempts triggered this alert?* and *Which monitored file changed?* Open an alert to inspect its evidence, or follow file events as they arrive. Investigation and response remain under the operator’s control.

![AUTHOSEC console with synthetic SSH alerts and file events](docs/assets/console.png)

## What it does

| Capability | What you see |
| --- | --- |
| SSH detection | Five failed logins on the same host from one source IP within 60 seconds can trigger a stored alert. The detail view shows the five evidence records in order. |
| File integrity | Regular files are compared against a SHA-256 baseline. History records additions, modifications, removals and restorations. An unchanged scan adds no duplicate event. |
| Live monitoring | PostgreSQL signals committed events to FastAPI. The browser receives a WebSocket message and fetches fresh records while preserving the selected file-event filter. |
| Investigation and export | Inspect UTC timestamps, source IPs, ports, users and authentication methods. Export one alert to CSV or print its evidence to PDF. |
| Recovery | A local backup utility creates a PostgreSQL dump and verifies it by restoring it into a temporary database. |

## Inside an alert

![Selected SSH alert with five synthetic evidence records and CSV and PDF controls](docs/assets/evidence.png)

Both screenshots use synthetic records. The addresses shown are examples.

## Architecture and stack

| Layer | Implementation |
| --- | --- |
| Collection | Linux systemd journal, OpenSSH logs, Python collectors and systemd timers |
| Detection and storage | PostgreSQL 17, SQL detection rules, ordered evidence and file-change history |
| API | Python, FastAPI, psycopg 3, Uvicorn and WebSockets |
| Console | React, TypeScript and Vite; Lucide icons, a Three.js wire illustration and locally bundled fonts |
| Verification | pytest, PostgreSQL integration checks, frontend build and a local end-to-end check |

The SSH collector reads journal entries and uses their cursors to identify events. The file monitor periodically scans the configured directory. Both write to PostgreSQL. The console reads through the local API. A file changed and restored between two scans can go unobserved.

## Install and run

Use a **local Kali Linux host** for the documented setup. Have Python with venv support, Node.js 24 with npm, Git, OpenSSH, systemd and Docker available.

1. On this repository’s GitHub page, use **Code → HTTPS** to copy the clone URL. Clone into the project location expected by the supplied user timer.

   ```bash
   mkdir -p "$HOME/Projects"
   read -r -p "Repository HTTPS URL: " repo_url
   git clone -- "$repo_url" "$HOME/Projects/AUTHOSEC"
   cd "$HOME/Projects/AUTHOSEC"
   ```

2. Follow [First installation](docs/INSTALL.md) to install dependencies, provision PostgreSQL, configure the application role and install the timers.
3. Start the API and console in separate terminals. Open **http://127.0.0.1:5173**. API documentation is available at **http://127.0.0.1:8000/docs**.

   ```bash
   # Terminal 1 — project root
   export PGPASSFILE="$HOME/.config/authosec/app.pgpass"
   AUTHOSEC_EVENT_SOURCE=postgres .venv/bin/python -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000
   ```
   ```bash
   # Terminal 2 — project root
   cd frontend
   npm run dev
   ```

## Verify the installation

With both servers and both timers running, execute this from the project root:

```bash
bash deploy/verify-local.sh
```

Expected final line: `AUTHOSEC LOCAL MVP: PASS`. The check creates one small test file in the watched directory. To examine the detection rule in isolation, use `backend/tests/sql/verify_ssh_alert_storage.sql`; its fixtures are rolled back.

## Repository guide

| Path | Contents |
| --- | --- |
| `backend/app/` | SSH parsing and collection, event access, FastAPI routes and live notifications |
| `backend/tools/` | File integrity commands and local verification |
| `backend/sql/` | Ordered PostgreSQL migrations |
| `backend/tests/` | Python and SQL checks |
| `frontend/` | The English-language monitoring console and documentation view |
| `deploy/` | Service definitions and operations scripts |
| `docs/` | Installation, operator guide, logo and synthetic screenshots |

## Operating scope

The documented setup binds the API, dashboard and database port to loopback. The console can display sensitive hostnames, IP addresses, users and file paths from your own machine. Multi-host ingestion, public network exposure and multi-user access control are outside this local release. Store credentials, live logs and backups outside the repository.

[Operator guide](docs/OPERATOR-GUIDE.md) · [Security reporting](SECURITY.md)

## Verify a fresh installation

After installing the [dependencies](docs/INSTALL.md), run
`bash deploy/verify-clean.sh` for a disposable PostgreSQL 17 test.
It checks the application login, migrations and detection rule, then sends
synthetic SSH and file events through the API and WebSocket listener.
It does not require access to your journal or installed systemd timers.

[Frontend dependency notices](frontend/public/THIRD-PARTY-NOTICES.txt)

## License

AUTHOSEC is available under the [MIT License](LICENSE). Third-party components retain their own licenses.

### Report export checks

Run `cd frontend && npm test` after `npm ci`. The tests check CSV row order,
quoting and spreadsheet-safe text. They also simulate printing and verify that
the dashboard title is restored on success or error. For a visual check, open
an alert, choose **Print / PDF** and confirm the preview contains the selected
alert and its five evidence rows without the dashboard controls.
