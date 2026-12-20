"""Administrative backup CLI; restore only with all studio writers stopped."""
import argparse
import hashlib
import json
import os
import sqlite3
import tempfile
from pathlib import Path
from contextlib import closing

def connect_read(path):
    return sqlite3.connect(Path(path).resolve().as_uri()+"?mode=ro", uri=True)

def verify(path):
    with closing(connect_read(path)) as db:
        if db.execute("PRAGMA integrity_check").fetchall() != [("ok",)]:
            raise ValueError("SQLite integrity failure")
        if db.execute("PRAGMA foreign_key_check").fetchone():
            raise ValueError("Foreign key integrity failure")
        tables = {r[0] for r in db.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        if not tables.intersection({"templates","virtual_identities"}):
            raise ValueError("Not a recognized studio database")
        count = 0
        if "virtual_photos" in tables:
            for digest, identity, raw, data in db.execute("SELECT digest,identity,metadata,data FROM virtual_photos"):
                meta = json.loads(raw)
                if hashlib.sha256(data).hexdigest()!=digest or meta.get("digest")!=digest or meta.get("identity")!=identity:
                    raise ValueError("Reference integrity failure: "+digest)
                count += 1
        return {"tables":sorted(tables),"verified_references":count}

def copy_database(source, target):
    source, target = Path(source).resolve(), Path(target).resolve()
    if source == target or target.exists():
        raise FileExistsError("Destination must not exist")
    if any(Path(str(target)+suffix).exists() for suffix in ("-wal","-shm","-journal")):
        raise ValueError("Destination has SQLite sidecar files")
    fd, name = tempfile.mkstemp(prefix=".studio-backup-",dir=target.parent)
    os.close(fd)
    temp = Path(name)
    try:
        with closing(connect_read(source)) as src, closing(sqlite3.connect(temp)) as dst:
            src.backup(dst)
            dst.execute("PRAGMA journal_mode=DELETE")
        report = verify(temp)
        with temp.open("rb") as stream:
            os.fsync(stream.fileno())
        os.link(temp,target)  # atomic publication; never overwrite
        return report
    finally:
        temp.unlink(missing_ok=True)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    sub=p.add_subparsers(dest="action",required=True)
    for action in ("backup","restore"):
        cmd=sub.add_parser(action)
        cmd.add_argument("source")
        cmd.add_argument("target")
        if action=="restore":
            cmd.add_argument("--offline",action="store_true",required=True)
    sub.add_parser("verify").add_argument("source")
    args=p.parse_args()
    if args.action=="verify":
        result=verify(args.source)
    else:
        if args.action=="restore":
            verify(args.source)
        result=copy_database(args.source,args.target)
    print(json.dumps(result,indent=2))

if __name__=="__main__":
    main()
