-- Each execution commits one distinct synthetic alert to the local demo database.
BEGIN;
SET LOCAL ROLE authosec_app;
SELECT 'authosec-live-' || left(gen_random_uuid()::text, 8) AS demo_host,
       now() - interval '60 seconds' AS first_at
\gset
INSERT INTO public.ssh_events
    (journal_cursor, occurred_at, host, username, source_ip, source_port, method, outcome)
SELECT :'demo_host' || '-' || i, :'first_at'::timestamptz + i * interval '15 seconds',
       :'demo_host', 'demo', '192.0.2.21'::inet, 52000+i, 'password', 'failure'
FROM generate_series(0, 4) AS i ORDER BY i;
SELECT id, :'demo_host' AS host FROM public.ssh_alerts
WHERE rule_id = 'ssh.failed_login_burst.v1' AND trigger_cursor = :'demo_host' || '-4';
COMMIT;
