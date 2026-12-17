import argparse
import hashlib
import json
import sqlite3
import zipfile
from pathlib import Path

PLATFORMS=("pinterest","facebook","instagram","youtube","tiktok")

def connect(database):
    db=sqlite3.connect(database,timeout=10)
    db.row_factory=sqlite3.Row
    db.executescript("""
    CREATE TABLE IF NOT EXISTS publishing_jobs (
      id INTEGER PRIMARY KEY, platform TEXT NOT NULL, account TEXT NOT NULL,
      package TEXT NOT NULL, digest TEXT NOT NULL, state TEXT NOT NULL,
      UNIQUE(platform,account,digest));
    CREATE TABLE IF NOT EXISTS publishing_audit (
      id INTEGER PRIMARY KEY, job INTEGER NOT NULL, action TEXT NOT NULL,
      actor TEXT NOT NULL, created TEXT DEFAULT CURRENT_TIMESTAMP);
    """)
    return db

def validate(package):
    package=Path(package)
    if package.stat().st_size>520*1024*1024:
        raise ValueError("Package too large")
    with package.open("rb") as f:
        checksum=hashlib.file_digest(f,"sha256").hexdigest()
    with zipfile.ZipFile(package) as z:
        entries=z.infolist()
        if len(entries)>120 or len({i.filename for i in entries})!=len(entries) or sum(i.file_size for i in entries)>520*1024*1024:
            raise ValueError("Invalid archive limits")
        for i in entries:
            p=Path(i.filename)
            if p.is_absolute() or ".." in p.parts or "\\" in i.filename:
                raise ValueError("Unsafe archive path")
        if z.getinfo("manifest.json").file_size>1024*1024:
            raise ValueError("Manifest too large")
        manifest=json.loads(z.read("manifest.json"))
        files=manifest["files"]
        if manifest.get("schema_version")!=1 or not 1<=len(files)<=100:
            raise ValueError("Invalid manifest")
        for row in files:
            with z.open(row["path"]) as f:
                if hashlib.file_digest(f,"sha256").hexdigest()!=row["sha256"]:
                    raise ValueError("Media checksum mismatch")
    return checksum

def operate(database,action,job=None,package=None,platform=None,account=None,actor="operator"):
    if not actor.strip() or len(actor)>120:
        raise ValueError("Invalid actor")
    db=connect(database)
    try:
        with db:
            if action=="list":
                return [dict(r) for r in db.execute("SELECT * FROM publishing_jobs ORDER BY id")]
            if action=="audit":
                return [dict(r) for r in db.execute("SELECT * FROM publishing_audit WHERE job=? ORDER BY id",(job,))]
            if action=="add":
                if platform not in PLATFORMS or not account or len(account)>120:
                    raise ValueError("Invalid destination")
                package=str(Path(package).resolve())
                checksum=validate(package)
                cur=db.execute("INSERT OR IGNORE INTO publishing_jobs(platform,account,package,digest,state) VALUES(?,?,?,?,?)",(platform,account,package,checksum,"pending"))
                row=db.execute("SELECT * FROM publishing_jobs WHERE platform=? AND account=? AND digest=?",(platform,account,checksum)).fetchone()
                if cur.rowcount:
                    db.execute("INSERT INTO publishing_audit(job,action,actor) VALUES(?,?,?)",(row["id"],"created",actor))
                return dict(row)
            row=db.execute("SELECT * FROM publishing_jobs WHERE id=?",(job,)).fetchone()
            if row is None:
                raise ValueError("Unknown job")
            transitions={"approve":("pending","approved"),"dry-run":("approved","simulated"),"cancel":(row["state"],"cancelled")}
            if action not in transitions or (action=="cancel" and row["state"] not in ("pending","approved")):
                raise ValueError("Invalid action")
            before,after=transitions[action]
            if row["state"]!=before:
                raise ValueError("Invalid job state")
            if action in ("approve","dry-run") and validate(row["package"])!=row["digest"]:
                raise ValueError("Package changed")
            cur=db.execute("UPDATE publishing_jobs SET state=? WHERE id=? AND state=?",(after,job,before))
            if cur.rowcount!=1:
                raise ValueError("Concurrent state change")
            db.execute("INSERT INTO publishing_audit(job,action,actor) VALUES(?,?,?)",(job,action,actor))
            return dict(db.execute("SELECT * FROM publishing_jobs WHERE id=?",(job,)).fetchone())
    finally:
        db.close()

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--database",required=True)
    p.add_argument("--actor",default="operator")
    sub=p.add_subparsers(dest="action",required=True)
    add=sub.add_parser("add")
    add.add_argument("package")
    add.add_argument("--platform",choices=PLATFORMS,required=True)
    add.add_argument("--account",required=True)
    sub.add_parser("list")
    for action in ("approve","dry-run","cancel","audit"):
        sub.add_parser(action).add_argument("job",type=int)
    print(json.dumps(operate(**vars(p.parse_args())),indent=2))

if __name__=="__main__":
    main()
