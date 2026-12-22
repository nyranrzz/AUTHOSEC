import subprocess
import sys


def invoke(command, folder, baseline):
    return subprocess.run(
        [sys.executable, "-m", "backend.tools.file_integrity", command, folder, baseline],
        capture_output=True, text=True,
    )


def test_compare_with_original_baseline(tmp_path):
    folder = tmp_path / "watch"
    folder.mkdir()
    baseline = tmp_path / "baseline.json"
    (folder / "old").write_bytes(b"old")
    (folder / "changed").write_bytes(b"a")
    assert invoke("init", folder, baseline).returncode == 0
    assert invoke("check", folder, baseline).stdout == "CLEAN\n"
    (folder / "old").unlink()
    (folder / "changed").write_bytes(b"b")
    (folder / "new").write_bytes(b"new")
    assert invoke("init", folder, baseline).returncode == 2
    result = invoke("check", folder, baseline)
    assert result.returncode == 1
    assert result.stdout.splitlines() == ['MODIFIED "changed"', 'ADDED "new"', 'REMOVED "old"']


def test_baseline_location_and_symlinks(tmp_path):
    folder = tmp_path / "watch"
    folder.mkdir()
    baseline = tmp_path / "baseline.json"
    target = tmp_path / "outside"
    target.write_text("one")
    (folder / "link").symlink_to(target)
    (folder / "loop").symlink_to(folder, target_is_directory=True)
    assert invoke("init", folder, folder / "invalid").returncode == 2
    assert invoke("init", folder, baseline).returncode == 0
    target.write_text("two")
    assert invoke("check", folder, baseline).returncode == 0
    baseline.write_text("invalid")
    assert invoke("check", folder, baseline).returncode == 2
