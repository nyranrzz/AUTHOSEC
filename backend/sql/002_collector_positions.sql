BEGIN;

CREATE TABLE IF NOT EXISTS public.collector_positions (
    source_name text PRIMARY KEY,
    last_cursor text
);

GRANT SELECT, INSERT ON public.collector_positions TO authosec_app;
GRANT UPDATE (last_cursor) ON public.collector_positions TO authosec_app;

COMMIT;
