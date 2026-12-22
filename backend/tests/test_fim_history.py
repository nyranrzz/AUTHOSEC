import os

import pytest

from backend.app.stored_alerts import open_connection
from backend.tools.file_integrity import save_baseline, scan
from backend.tools.fim_history import get_scope, record


@pytest.mark.skipif(os.environ.get("AUTHOSEC_TEST_POSTGRES") != "1", reason="PostgreSQL integration")
def test_fim_history(tmp_path):
    root = tmp_path / "watch"
    root.mkdir()
    config = root / "settings.conf"
    config.write_bytes(b"original")
    path = tmp_path / "baseline.json"
    save_baseline(path, root, scan(root))
    host, key, baseline = get_scope(root, path)
    with open_connection() as conn, conn.transaction(force_rollback=True):
        def run():
            return record(conn, root, host, key, baseline)
        assert run() == []
        config.write_bytes(b"changed")
        assert run() == [("MODIFIED", "settings.conf")]
        assert run() == []
        config.write_bytes(b"original")
        assert run() == [("RESTORED", "settings.conf")]
        config.unlink()
        assert run() == [("REMOVED", "settings.conf")]
        config.write_bytes(b"original")
        extra = root / "notes"
        extra.touch()
        assert run() == [("ADDED", "notes"), ("RESTORED", "settings.conf")]
        extra.unlink()
        assert run() == [("RESTORED", "notes")]
        assert run() == []
        count, = conn.execute("SELECT count(*) FROM public.fim_events WHERE scope_key=%s", (key,)).fetchone()
        assert count == 6
