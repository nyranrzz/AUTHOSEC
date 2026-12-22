BEGIN;

CREATE TABLE IF NOT EXISTS public.ssh_alerts (
    id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    rule_id text NOT NULL,
    trigger_cursor text NOT NULL
        REFERENCES public.ssh_events (journal_cursor),
    created_at timestamptz NOT NULL DEFAULT now(),

    UNIQUE (rule_id, trigger_cursor)
);

CREATE TABLE IF NOT EXISTS public.ssh_alert_evidence (
    alert_id bigint NOT NULL
        REFERENCES public.ssh_alerts (id),
    position smallint NOT NULL CHECK (position > 0),
    event_cursor text NOT NULL
        REFERENCES public.ssh_events (journal_cursor),

    PRIMARY KEY (alert_id, position),
    UNIQUE (alert_id, event_cursor)
);

GRANT SELECT, INSERT ON public.ssh_alerts TO authosec_app;
GRANT SELECT, INSERT ON public.ssh_alert_evidence TO authosec_app;
GRANT USAGE ON SEQUENCE public.ssh_alerts_id_seq TO authosec_app;

COMMIT;
