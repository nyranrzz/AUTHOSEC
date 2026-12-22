BEGIN;

SELECT 'CREATE ROLE authosec_app LOGIN'
WHERE NOT EXISTS (
    SELECT 1 FROM pg_roles WHERE rolname = 'authosec_app'
)
\gexec

CREATE TABLE IF NOT EXISTS public.ssh_events (
    journal_cursor text PRIMARY KEY,
    occurred_at    timestamptz NOT NULL,
    host           text NOT NULL,
    username       text NOT NULL,
    source_ip      inet NOT NULL,
    source_port    integer NOT NULL CHECK (source_port BETWEEN 1 AND 65535),
    method         text NOT NULL,
    outcome        text NOT NULL CHECK (outcome IN ('success', 'failure'))
);

GRANT CONNECT ON DATABASE authosec TO authosec_app;
GRANT USAGE ON SCHEMA public TO authosec_app;
GRANT SELECT, INSERT ON public.ssh_events TO authosec_app;

COMMIT;
