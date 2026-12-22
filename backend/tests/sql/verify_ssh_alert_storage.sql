-- Run in psql. All test rows disappear at ROLLBACK; identity sequences can advance.
BEGIN;
SET LOCAL ROLE authosec_app;
DO $$
DECLARE
    label text := 'authosec-test-' || gen_random_uuid()::text;
    base_time timestamptz := '2000-01-01 00:00:00+00';
    evidence text[];
    expected text[];
    alert_count integer;
BEGIN
    INSERT INTO public.ssh_events
        (journal_cursor, occurred_at, host, username, source_ip, source_port, method, outcome)
    SELECT label || i, base_time + i * interval '10 seconds', label, 'demo',
           '192.0.2.10'::inet, 51000+i, 'password', 'failure'
    FROM generate_series(0, 3) i;

    IF EXISTS (SELECT 1 FROM public.ssh_alerts WHERE trigger_cursor LIKE label || '%') THEN
        RAISE EXCEPTION 'Four failures unexpectedly created an alert';
    END IF;

    INSERT INTO public.ssh_events VALUES
       (label || 'success', base_time + interval '40 seconds', label,
        'demo', '192.0.2.10', 51004, 'publickey', 'success'),
       (label || 'other', base_time + interval '45 seconds', label,
        'demo', '192.0.2.20', 51005, 'password', 'failure'),
       (label || '4', base_time + interval '60 seconds', label,
        'demo', '192.0.2.10', 51006, 'password', 'failure');

    INSERT INTO public.ssh_events SELECT * FROM public.ssh_events
    WHERE journal_cursor = label || '4'
    ON CONFLICT (journal_cursor) DO NOTHING;

    INSERT INTO public.ssh_events VALUES
       (label || '5', base_time + interval '60 seconds', label,
        'demo', '192.0.2.10', 51007, 'password', 'failure');

    SELECT count(*) INTO alert_count FROM public.ssh_alerts
    WHERE trigger_cursor LIKE label || '%';
    IF alert_count <> 1 THEN
        RAISE EXCEPTION 'Expected one alert, got %', alert_count;
    END IF;

    SELECT array_agg(ev.event_cursor ORDER BY ev.position) INTO evidence
    FROM public.ssh_alert_evidence ev JOIN public.ssh_alerts a ON a.id = ev.alert_id
    WHERE a.rule_id = 'ssh.failed_login_burst.v1' AND a.trigger_cursor = label || '4';
    SELECT array_agg(label || i ORDER BY i) INTO expected FROM generate_series(0, 4) i;
    IF evidence IS DISTINCT FROM expected THEN
        RAISE EXCEPTION 'Evidence mismatch: %', evidence;
    END IF;
    RAISE NOTICE 'PASS: 4 failures -> 0 alerts; 5th at 60s -> 1 alert, 5 ordered evidence rows; replay and 6th -> no extra alert';
END;
$$;
ROLLBACK;
