"""Initialize and compare SHA-256 baselines for regular files on Linux."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import stat
import sys
from tempfile import NamedTemporaryFile


def raise_walk_error(error):
    raise error


def hash_regular_file(directory_fd, name):
    flags = os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK
    with os.fdopen(os.open(name, flags, dir_fd=directory_fd), "rb") as stream:
        before = os.fstat(stream.fileno())
        if not stat.S_ISREG(before.st_mode):
            raise OSError(f"File type changed while reading: {name!r}")
        digest = hashlib.file_digest(stream, "sha256").hexdigest()
        after = os.fstat(stream.fileno())
        if (before.st_size, before.st_ctime_ns) != (after.st_size, after.st_ctime_ns):
            raise OSError(f"File changed while reading: {name!r}")
    return digest


def scan(root):
    files = {}
    for folder, _, names, directory_fd in os.fwalk(root, onerror=raise_walk_error):
        for name in names:
            info = os.stat(name, dir_fd=directory_fd, follow_symlinks=False)
            if stat.S_ISREG(info.st_mode):
                path = (Path(folder) / name).relative_to(root)
                files[str(path)] = hash_regular_file(directory_fd, name)
    return files


def save_baseline(path, root, files):
    with NamedTemporaryFile(mode="w", encoding="utf-8", dir=path.parent, delete=False) as tmp:
        try:
            json.dump({"version": 1, "root": str(root), "files": files}, tmp, sort_keys=True)
            tmp.flush()
            os.fsync(tmp.fileno())
            os.link(tmp.name, path)
        finally:
            os.unlink(tmp.name)


def load_baseline(root, path):
    with path.open(encoding="utf-8") as stream:
        baseline = json.load(stream)
    if (not isinstance(baseline, dict) or baseline.get("version") != 1
            or baseline.get("root") != str(root) or not isinstance(baseline.get("files"), dict)):
        raise ValueError("Baseline format or monitored directory mismatch.")
    return baseline["files"]


def file_changes(previous, current):
    for name in sorted(previous.keys() | current.keys()):
        if name not in previous:
            status = "ADDED"
        elif name not in current:
            status = "REMOVED"
        elif previous[name] != current[name]:
            status = "MODIFIED"
        else:
            continue
        yield name, status


def run(command, root, path):
    root = root.resolve(strict=True)
    if not root.is_dir() or path.resolve().is_relative_to(root):
        raise ValueError("Select a directory and keep its baseline outside it.")
    if command == "init":
        save_baseline(path, root, scan(root))
        print("BASELINE", path)
        return 0

    previous = load_baseline(root, path)
    current = scan(root)
    changed = False
    for name, status in file_changes(previous, current):
        print(status, json.dumps(name, ensure_ascii=True))
        changed = True
    if not changed:
        print("CLEAN")
    return 1 if changed else 0


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("init", "check"))
    parser.add_argument("directory", type=Path)
    parser.add_argument("baseline", type=Path)
    args = parser.parse_args()
    try:
        return run(args.command, args.directory, args.baseline)
    except (OSError, ValueError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
