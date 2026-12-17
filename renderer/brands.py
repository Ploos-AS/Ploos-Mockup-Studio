import argparse
import json
import re
import sqlite3
from pathlib import Path
from urllib.parse import urlsplit
from renderer.social import PRESETS

def validate(profile):
    ident=profile["id"]
    if not isinstance(ident,str) or not re.fullmatch(r"[a-z0-9_-]{1,80}",ident):
        raise ValueError("Invalid brand ID")
    name=profile["name"]
    if not isinstance(name,str) or not name.strip() or len(name)>120:
        raise ValueError("Invalid name")
    url=profile["url"]
    u=urlsplit(url)
    if u.scheme!="https" or not u.hostname or u.username or u.password or len(url)>500:
        raise ValueError("Invalid HTTPS URL")
    presets=profile.get("presets",[])
    if not isinstance(presets,list) or len(set(presets))!=len(presets) or any(p not in PRESETS for p in presets):
        raise ValueError("Invalid presets")
    colors=profile.get("colors",{})
    if not isinstance(colors,dict) or any(not isinstance(v,str) or not re.fullmatch(r"#[0-9a-fA-F]{6}",v) for v in colors.values()):
        raise ValueError("Invalid colors")
    for key in ("templates","hashtags"):
        values=profile.get(key,[])
        if not isinstance(values,list) or len(values)>100 or any(not isinstance(v,str) or len(v)>100 for v in values):
            raise ValueError("Invalid "+key)
    return {"schema_version":1,"id":ident,"name":name,"url":url,"presets":presets,"colors":colors,"templates":profile.get("templates",[]),"hashtags":profile.get("hashtags",[])}

def operate(database, action, profile=None, ident=None):
    with sqlite3.connect(database) as db:
        db.execute("CREATE TABLE IF NOT EXISTS brands (id TEXT PRIMARY KEY, profile TEXT NOT NULL)")
        if action=="add":
            profile=validate(profile)
            db.execute("INSERT INTO brands VALUES (?,?)",(profile["id"],json.dumps(profile)))
            return profile
        if action=="list":
            return [json.loads(r[0]) for r in db.execute("SELECT profile FROM brands ORDER BY id")]
        if action=="get":
            row=db.execute("SELECT profile FROM brands WHERE id=?",(ident,)).fetchone()
            if row is None:
                raise ValueError("Unknown brand")
            return json.loads(row[0])
        raise ValueError("Unknown action")

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--database",required=True)
    sub=p.add_subparsers(dest="action",required=True)
    sub.add_parser("list")
    sub.add_parser("get").add_argument("id")
    sub.add_parser("add").add_argument("file")
    a=p.parse_args()
    profile=json.loads(Path(a.file).read_text()) if a.action=="add" else None
    print(json.dumps(operate(a.database,a.action,profile,getattr(a,"id",None)),indent=2))

if __name__=="__main__":
    main()
