import argparse
import hashlib
import io
import json
import sqlite3
from pathlib import Path
from PIL import Image, ImageFont

def operate(database, action, source=None, kind=None, name="", license="", attribution="", brand="", digest=None, output=None):
    with sqlite3.connect(database) as db:
        db.execute("CREATE TABLE IF NOT EXISTS studio_assets (digest TEXT PRIMARY KEY, kind TEXT NOT NULL, metadata TEXT NOT NULL, data BLOB NOT NULL)")
        if action=="add":
            if kind not in ("logo","watermark","font"):
                raise ValueError("Invalid asset type")
            if not name.strip() or not license.strip() or any(len(v)>500 for v in (name,license,attribution,brand)):
                raise ValueError("Invalid metadata; name and license required")
            with Path(source).open("rb") as f:
                data=f.read(10*1024*1024+1)
            if not data or len(data)>10*1024*1024:
                raise ValueError("Invalid asset size")
            if kind=="font":
                if data[:4] not in (b"OTTO",b"\x00\x01\x00\x00"):
                    raise ValueError("Expected TTF or OTF")
                ImageFont.truetype(io.BytesIO(data),24)
            else:
                with Image.open(io.BytesIO(data)) as im:
                    if im.format!="PNG" or im.width*im.height>12000000:
                        raise ValueError("Expected PNG up to 12 MP")
                    im.load()
            digest=hashlib.sha256(data).hexdigest()
            meta=dict(digest=digest,kind=kind,name=name,license=license,attribution=attribution,brand=brand,size=len(data))
            db.execute("INSERT INTO studio_assets VALUES (?,?,?,?)",(digest,kind,json.dumps(meta),data))
            return meta
        if action=="list":
            return [json.loads(row[0]) for row in db.execute("SELECT metadata FROM studio_assets ORDER BY digest")]
        if action=="extract":
            row=db.execute("SELECT metadata,data FROM studio_assets WHERE digest=?",(digest,)).fetchone()
            if row is None:
                raise ValueError("Unknown asset")
            if hashlib.sha256(row[1]).hexdigest()!=digest:
                raise ValueError("Asset integrity failure")
            with Path(output).open("xb") as f:
                f.write(row[1])
            return json.loads(row[0])
        raise ValueError("Unknown action")

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--database",required=True)
    sub=p.add_subparsers(dest="action",required=True)
    add=sub.add_parser("add")
    add.add_argument("source")
    add.add_argument("--kind",choices=["logo","watermark","font"],required=True)
    add.add_argument("--name",required=True)
    add.add_argument("--license",required=True)
    add.add_argument("--attribution",default="")
    add.add_argument("--brand",default="")
    sub.add_parser("list")
    ext=sub.add_parser("extract")
    ext.add_argument("digest")
    ext.add_argument("output")
    a=vars(p.parse_args())
    print(json.dumps(operate(**a),indent=2))

if __name__=="__main__":
    main()
