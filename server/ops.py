"""Offline local backup and restore. Run as python -m server.ops --help."""

import argparse
import json
import os
import shutil
import sqlite3
import tempfile
import time
import zipfile
from pathlib import Path


def backup(source, archive):
    source = Path(source).resolve()
    archive = Path(archive).resolve()
    if archive.exists() or source in archive.parents:
        raise ValueError("Choose a new archive outside the private directory.")
    if not (source / "workspace.db").is_file():
        raise ValueError("Local SQLite workspace not found.")
    with tempfile.TemporaryDirectory() as tmp:
        snapshot = Path(tmp) / "workspace.db"
        with sqlite3.connect(source / "workspace.db") as live, sqlite3.connect(snapshot) as dest:
            live.backup(dest)
        with zipfile.ZipFile(archive, "x", zipfile.ZIP_DEFLATED) as z:
            z.write(snapshot, "workspace.db")
            for name in ("local-secret.key", "oidc-session.key"):
                if (source / name).is_file():
                    z.write(source / name, name)
            for directory in ("blobs", "erased"):
                for path in (source / directory).rglob("*"):
                    if path.is_file() and not path.is_symlink():
                        z.write(path, path.relative_to(source).as_posix())
            z.writestr("backup.json", json.dumps({"format": 1, "created": time.time()}))
    if os.name != "nt":
        archive.chmod(0o600)


def restore(archive, destination, journal):
    dest = Path(destination).resolve()
    journal = Path(journal).resolve()
    if dest.exists():
        raise ValueError("Restore requires a new destination directory.")
    if not journal.is_dir():
        raise ValueError(
            "Provide the current private data directory so later erasures are reapplied."
        )
    with zipfile.ZipFile(archive) as z:
        info = json.loads(z.read("backup.json"))
        if info.get("format") != 1:
            raise ValueError("Unknown backup format.")
        if any(dest not in (dest / n).resolve().parents for n in z.namelist()):
            raise ValueError("Unsafe archive path.")
        dest.mkdir(parents=True)
        z.extractall(dest)
    with sqlite3.connect(dest / "workspace.db") as c:
        for mark in (journal / "blobs" / "erased").glob("*.json"):
            owner = mark.stem
            stamp = json.loads(mark.read_text())["at"]
            if stamp < info["created"]:
                continue
            c.execute(
                "DELETE FROM run_steps WHERE run_id IN (SELECT id FROM runs WHERE owner=?)",
                (owner,),
            )
            for table in ("records", "runs", "events"):
                c.execute("DELETE FROM " + table + " WHERE owner=?", (owner,))
            private = (dest / "blobs" / owner).resolve()
            if (dest / "blobs").resolve() in private.parents and private.is_dir():
                shutil.rmtree(private)
        c.execute("DELETE FROM sessions")
        assert c.execute("PRAGMA integrity_check").fetchone()[0] == "ok"
    print("Restored to a new directory. Keep dispatch disabled until receipts are reconciled.")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("backup")
    p.add_argument("source")
    p.add_argument("archive")
    p = sub.add_parser("restore")
    p.add_argument("archive")
    p.add_argument("destination")
    p.add_argument("current_private_directory")
    args = ap.parse_args()
    if args.cmd == "backup":
        backup(args.source, args.archive)
    else:
        restore(args.archive, args.destination, args.current_private_directory)
