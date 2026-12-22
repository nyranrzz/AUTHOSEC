<p align="center"><img src="docs/assets/authosec.svg" width="68" height="68" alt="AUTHOSEC logo"></p>

# AUTHOSEC

**Monitor failed SSH logins and file changes on a single Linux host.**

![Linux](https://img.shields.io/badge/Linux-systemd-19211d)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-17-336791)
![API](https://img.shields.io/badge/API-FastAPI-00796b)
![Console](https://img.shields.io/badge/Console-React%20%2B%20TypeScript-245878)
[![License](https://img.shields.io/badge/License-MIT-b8f56a)](LICENSE)

AUTHOSEC groups failed SSH logins into alerts and keeps the five events that triggered each one. Open an alert to see which accounts were targeted, where the attempts came from and when they happened. The same console tracks changes to files in a directory you choose.

[Quick start](#quick-start) · [Installation](docs/INSTALL.md) · [Operator guide](docs/OPERATOR-GUIDE.md) · [Verification](#verification) · [Security](SECURITY.md)

![AUTHOSEC console showing SSH alerts and file changes](docs/assets/console.png)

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

For example, five failures at 0, 10, 20, 30 and 60 seconds from one IP on one host cross the threshold. Replaying the same journal entries does not create another alert. The [SQL test](backend/tests/sql/verify_ssh_alert_storage.sql) checks this boundary and the order of the evidence. The operator decides how to respond.

## How it works

```mermaid
flowchart TD
    J[OpenSSH journal] --> C[Python collector]
    D[Watched directory] --> F[SHA-256 baseline comparison]
    C -->|SSH events| P[(PostgreSQL 17)]
    F -->|File changes| P
    P -->|Commit notifications| A[FastAPI]
    A -->|WebSocket updates| U[React console]
    U -->|REST requests| A
    A -->|Read evidence and history| P
```

Two systemd timers run the collector and file monitor. The collector uses journal cursors to recognize records it has already imported. The file monitor compares snapshots, so a change that is undone between scans can go undetected.

After a transaction commits, the API forwards a notification over WebSocket. The console requests fresh data through REST and keeps the current file filter.

## Quick start

The documented setup uses Kali Linux, Python with venv, Node.js 24, npm, Docker, Git, OpenSSH and systemd. The user timer expects the following checkout path.

```bash
mkdir -p "$HOME/Projects"
git clone https://github.com/nyranrzz/AUTHOSEC.git "$HOME/Projects/AUTHOSEC"
cd "$HOME/Projects/AUTHOSEC"
```

**Try it with synthetic events.** Install the [dependencies](docs/INSTALL.md#1-dependencies), then run the isolated test below. It uses a temporary PostgreSQL 17 container and removes it on exit. No local journal access or timer installation is required.

```bash
bash deploy/verify-clean.sh
```

**Monitor your own host.** Complete the [installation guide](docs/INSTALL.md) to configure the database, credentials and timers. Start the API and console in separate terminals from the repository root.

```bash
# Terminal 1
export PGPASSFILE="$HOME/.config/authosec/app.pgpass"
AUTHOSEC_EVENT_SOURCE=postgres .venv/bin/python -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000
```
```bash
# Terminal 2 — project root
cd frontend
npm run dev
```

Open the [console](http://127.0.0.1:5173) or explore the [API documentation](http://127.0.0.1:8000/docs).

## Verification

Results from the December 2026 release candidate on Kali Linux. Run these checks from the repository root.

| Check | Command | Recorded result |
| --- | --- | --- |
| PostgreSQL 17 and backend | `bash deploy/verify-clean.sh` | 36 tests passed. Synthetic collection, replay, both notification channels, alert details and file filtering passed. |
| CSV and print behavior | `(cd frontend && npm test)` | 3 tests passed, including cleanup after a print error. |
| TypeScript and production bundle | `(cd frontend && npm run build)` | Build completed. |

For a visual check, open an alert and select **Print / PDF**. The preview should contain five evidence rows and omit the dashboard controls.

With both servers and timers running, `bash deploy/verify-local.sh` checks the installed system. It creates a small file in the watched directory. A successful run ends with `AUTHOSEC LOCAL MVP: PASS`.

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

## License

Created by Nuran. AUTHOSEC is available under the [MIT License](LICENSE). See the [frontend dependency notices](frontend/public/THIRD-PARTY-NOTICES.txt) for third-party licenses.
