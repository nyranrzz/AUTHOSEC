BEGIN;

-- Hold writers during the initial backfill and trigger installation.
LOCK TABLE public.ssh_events IN SHARE ROW EXCLUSIVE MODE;

CREATE INDEX IF NOT EXISTS ssh_events_failure_window_idx
    ON public.ssh_events (host, source_ip, occurred_at, journal_cursor)
    WHERE outcome = 'failure';

-- The bounded scan includes the minute before the first candidate trigger.
-- For backfill, NULL bounds request the group's entire history.
CREATE OR REPLACE FUNCTION public.authosec_store_ssh_alerts(
    target_host text, target_ip inet, first_candidate timestamptz,
    last_candidate timestamptz
) RETURNS void LANGUAGE sql VOLATILE AS $$
    WITH ordered AS (
        SELECT e.journal_cursor, e.occurred_at,
               lag(e.occurred_at, 4) OVER w AS fourth_prior,
               lag(e.occurred_at, 5) OVER w AS fifth_prior,
               array_agg(e.journal_cursor) OVER (
                   w ROWS BETWEEN 4 PRECEDING AND CURRENT ROW
               ) AS evidence
        FROM public.ssh_events AS e
        WHERE e.host = target_host AND e.source_ip = target_ip
          AND e.outcome = 'failure'
          AND (first_candidate IS NULL
               OR e.occurred_at >= first_candidate - interval '60 seconds')
          AND (last_candidate IS NULL OR e.occurred_at <= last_candidate)
        WINDOW w AS (ORDER BY e.occurred_at, e.journal_cursor)
    ), hits AS (
        SELECT journal_cursor, evidence
        FROM ordered
        WHERE (first_candidate IS NULL OR occurred_at >= first_candidate)
          AND fourth_prior >= occurred_at - interval '60 seconds'
          AND (fifth_prior IS NULL OR fifth_prior < occurred_at - interval '60 seconds')
    ), added AS (
        INSERT INTO public.ssh_alerts (rule_id, trigger_cursor)
        SELECT 'ssh.failed_login_burst.v1', journal_cursor FROM hits
        ON CONFLICT (rule_id, trigger_cursor) DO NOTHING
        RETURNING id, trigger_cursor
    )
    INSERT INTO public.ssh_alert_evidence (alert_id, position, event_cursor)
    SELECT added.id, item.pos::smallint, item.cursor_value
    FROM added JOIN hits ON hits.journal_cursor = added.trigger_cursor
    CROSS JOIN LATERAL unnest(hits.evidence) WITH ORDINALITY
        AS item(cursor_value, pos);
$$;

-- Under the collector's default READ COMMITTED isolation, the next writer
-- sees the preceding writer's committed failures. The lock ends at commit.
CREATE OR REPLACE FUNCTION public.authosec_lock_ssh_writes()
RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
    PERFORM pg_advisory_xact_lock(17493, 17);
    RETURN NULL;
END;
$$;

CREATE OR REPLACE FUNCTION public.authosec_detect_inserted_ssh_failures()
RETURNS trigger LANGUAGE plpgsql AS $$
DECLARE
    affected record;
BEGIN
    FOR affected IN
        SELECT host, source_ip, min(occurred_at) AS first_at,
               max(occurred_at) + interval '60 seconds' AS last_at
        FROM inserted_events
        WHERE outcome = 'failure'
        GROUP BY host, source_ip
    LOOP
        PERFORM public.authosec_store_ssh_alerts(
            affected.host, affected.source_ip, affected.first_at, affected.last_at
        );
    END LOOP;
    RETURN NULL;
END;
$$;

CREATE OR REPLACE TRIGGER authosec_serialize_ssh_insert
BEFORE INSERT ON public.ssh_events
FOR EACH STATEMENT EXECUTE FUNCTION public.authosec_lock_ssh_writes();

CREATE OR REPLACE TRIGGER authosec_detect_ssh_insert
AFTER INSERT ON public.ssh_events
REFERENCING NEW TABLE AS inserted_events
FOR EACH STATEMENT EXECUTE FUNCTION public.authosec_detect_inserted_ssh_failures();

-- Reapplying the migration preserves alert IDs and their first evidence set.
DO $$
DECLARE
    source record;
BEGIN
    FOR source IN SELECT DISTINCT host, source_ip FROM public.ssh_events WHERE outcome = 'failure'
    LOOP
        PERFORM public.authosec_store_ssh_alerts(source.host, source.source_ip, NULL, NULL);
    END LOOP;
END;
$$;

COMMIT;
