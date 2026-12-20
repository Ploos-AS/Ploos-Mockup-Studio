import base64
import hashlib
import io
import json
import os
import re
import sqlite3
import sys
from pathlib import Path
from PIL import Image, ImageOps

def require_active_reference(db, cfg):
    reference = cfg.get("model_reference")
    if reference is None:
        return
    row = db.execute("SELECT identity,metadata,data FROM virtual_photos WHERE digest=?", (reference,)).fetchone()
    if row is None or hashlib.sha256(row[2]).hexdigest() != reference:
        raise ValueError("Missing or corrupt model reference")
    meta = json.loads(row[1])
    if meta.get("review_status") != "approved":
        raise ValueError("Model reference is not approved")
    provenance = cfg.get("model_provenance", {})
    if provenance.get("identity") != row[0] or any(provenance.get(k) != meta.get(k) for k in ("provider","license","garment","color","pose","scene")) or not meta.get("license"):
        raise ValueError("Model provenance changed")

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
            reference = cfg.pop("model_reference", None)
            cfg.pop("model_provenance", None)
            if reference is not None:
                if not isinstance(reference, str) or not re.fullmatch(r"[0-9a-f]{64}", reference):
                    raise ValueError("Invalid model reference")
                row = db.execute("SELECT identity,metadata,data FROM virtual_photos WHERE digest=?", (reference,)).fetchone()
                if row is None or hashlib.sha256(row[2]).hexdigest() != reference:
                    raise ValueError("Unknown or corrupt model reference")
                meta = json.loads(row[1])
                if meta.get("review_status") != "approved":
                    raise ValueError("Model reference must be approved")
                with Image.open(io.BytesIO(row[2])) as original:
                    expected = ImageOps.exif_transpose(original).convert("RGB").convert("RGBA")
                if expected.size != image.size or expected.tobytes() != image.tobytes():
                    raise ValueError("Base image does not match model reference")
                cfg["model_reference"] = reference
                cfg["model_provenance"] = {k: meta[k] for k in ("provider","license","garment","color","pose","scene")}
                cfg["model_provenance"]["identity"] = row[0]
                cfg["attribution"] = meta["provider"] + " / " + row[0] + " / " + reference
                cfg["license"] = meta["license"]
            cfg["schema_version"]=1
            cfg["assets"]={"base":"base.png"}
            buf=io.BytesIO()
            image.save(buf,format="PNG")
            db.execute("INSERT INTO templates VALUES (?,?,?)",(ident,json.dumps(cfg),buf.getvalue()))
            print(json.dumps({"id":ident}))
        elif ident:
            row=db.execute("SELECT image,manifest FROM templates WHERE id=?",(ident,)).fetchone()
            if row is None:
                raise ValueError("Unknown template")
            require_active_reference(db, json.loads(row[1]))
            print(json.dumps({"image":base64.b64encode(row[0]).decode()}))
        else:
            print(json.dumps([json.loads(row[0]) for row in db.execute("SELECT manifest FROM templates ORDER BY id")]))

if __name__=="__main__":
    run(sys.argv[1],sys.argv[2])
