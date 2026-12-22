BEGIN;
CREATE TABLE IF NOT EXISTS public.fim_events (
    id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    observed_at timestamptz NOT NULL DEFAULT clock_timestamp(),
    scope_key text NOT NULL,
    source_host text NOT NULL,
    root_dir text NOT NULL,
    relative_path bytea NOT NULL,
    kind text NOT NULL CHECK (kind IN ('ADDED', 'MODIFIED', 'REMOVED', 'RESTORED')),
    before_sha256 text,
    after_sha256 text
);
CREATE INDEX IF NOT EXISTS fim_events_scope_id_idx
    ON public.fim_events (scope_key, id DESC);
GRANT SELECT, INSERT ON public.fim_events TO authosec_app;
GRANT USAGE ON SEQUENCE public.fim_events_id_seq TO authosec_app;
COMMIT;
