BEGIN;
CREATE OR REPLACE FUNCTION public.authosec_notify_fim_event()
RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
    PERFORM pg_catalog.pg_notify('authosec_fim_events', '');
    RETURN NEW;
END;
$$;
CREATE OR REPLACE TRIGGER authosec_notify_fim_insert
AFTER INSERT ON public.fim_events
FOR EACH ROW EXECUTE FUNCTION public.authosec_notify_fim_event();
COMMIT;
