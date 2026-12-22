"""Keep all local database clients on the same loopback port."""
import os

PORT = int(os.environ.get("AUTHOSEC_DB_PORT", "55432"))
if not 1 <= PORT <= 65535:
    raise ValueError("AUTHOSEC_DB_PORT must be between 1 and 65535")

PG_DSN = f"host=127.0.0.1 port={PORT} dbname=authosec user=authosec_app connect_timeout=3"
