BEGIN;

CREATE OR REPLACE FUNCTION public.authosec_notify_ssh_alert()
RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
    -- An empty payload coalesces alerts from the same committed transaction.
    PERFORM pg_catalog.pg_notify('authosec_ssh_alerts', '');
    RETURN NEW;
END;
$$;

CREATE OR REPLACE TRIGGER authosec_notify_ssh_alert_insert
AFTER INSERT ON public.ssh_alerts
FOR EACH ROW EXECUTE FUNCTION public.authosec_notify_ssh_alert();

COMMIT;
