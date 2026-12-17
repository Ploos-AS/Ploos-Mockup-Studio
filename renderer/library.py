import base64
import io
import json
import os
import re
import sqlite3
import sys
from pathlib import Path
from PIL import Image, ImageOps

def run(method, ident):
    root = Path(os.environ.get("STUDIO_DATA", "/data"))
    root.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(root / "templates.sqlite3") as db:
        db.execute("CREATE TABLE IF NOT EXISTS templates (id TEXT PRIMARY KEY, manifest TEXT NOT NULL, image BLOB NOT NULL)")
        if method == "POST":
            data = json.load(sys.stdin)
            cfg = data["template"]
            ident = cfg["id"]
            if not re.fullmatch(r"[A-Za-z0-9_-]{1,80}", ident):
                raise ValueError("Invalid ID")
            raw = base64.b64decode(data["image"], validate=True)
            if len(raw) > 30*1024*1024:
                raise ValueError("Image too large")
            with Image.open(io.BytesIO(raw)) as im:
                if im.format not in ("PNG","JPEG") or im.width*im.height > 12000000:
                    raise ValueError("Invalid image")
                image = ImageOps.exif_transpose(im).convert("RGBA")
            if image.size != (cfg["canvas_width"],cfg["canvas_height"]):
                raise ValueError("Canvas mismatch")
            q = cfg["print_quad"]
            if len(q)!=4 or any(len(p)!=2 or not all(isinstance(v,(int,float)) for v in p) or not (0<=p[0]<=image.width and 0<=p[1]<=image.height) for p in q):
                raise ValueError("Invalid quad")
            for i in range(4):
                a,b,c = q[i],q[(i+1)%4],q[(i+2)%4]
                if (b[0]-a[0])*(c[1]-b[1])-(b[1]-a[1])*(c[0]-b[0])<=0:
                    raise ValueError("Invalid quad")
            cfg["schema_version"]=1
            cfg["assets"]={"base":"base.png"}
            buf=io.BytesIO()
            image.save(buf,format="PNG")
            db.execute("INSERT INTO templates VALUES (?,?,?)",(ident,json.dumps(cfg),buf.getvalue()))
            print(json.dumps({"id":ident}))
        elif ident:
            row=db.execute("SELECT image FROM templates WHERE id=?",(ident,)).fetchone()
            if row is None:
                raise ValueError("Unknown template")
            print(json.dumps({"image":base64.b64encode(row[0]).decode()}))
        else:
            print(json.dumps([json.loads(row[0]) for row in db.execute("SELECT manifest FROM templates ORDER BY id")]))

if __name__=="__main__":
    run(sys.argv[1],sys.argv[2])
