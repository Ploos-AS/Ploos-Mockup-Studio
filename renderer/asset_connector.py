import argparse
import hashlib
import io
import json
import re
from pathlib import Path
from PIL import Image

def transfer(source, output):
    source,output=Path(source).resolve(),Path(output).resolve()
    manifest=source/"manifest.json"
    if manifest.stat().st_size>1024*1024:
        raise ValueError("Manifest too large")
    data=json.loads(manifest.read_text())
    entries=data["assets"]
    if not 1<=len(entries)<=100:
        raise ValueError("Invalid collection size")
    seen=set()
    planned=[]
    for entry in entries:
        if entry["status"]!="produced":
            continue
        ident=entry["id"]
        if not re.fullmatch(r"[A-Za-z0-9_-]{1,80}",ident) or ident in seen:
            raise ValueError("Invalid or duplicate asset ID")
        seen.add(ident)
        name=entry.get("source") or entry["filename"]
        if Path(name).name!=name:
            raise ValueError("Invalid source filename")
        path=source/name
        if path.is_symlink() or not path.is_file():
            raise ValueError("Expected regular source file")
        digest=entry.get("sha256")
        if not isinstance(digest,str) or not re.fullmatch(r"[a-f0-9]{64}",digest):
            raise ValueError("Pin source SHA-256 before handoff")
        planned.append((ident,path,digest))
    if not planned:
        raise ValueError("No produced assets")
    output.mkdir(parents=True,exist_ok=False)
    result=[]
    for ident,path,digest in planned:
        with path.open("rb") as f:
            raw=f.read(32*1024*1024+1)
        if len(raw)>32*1024*1024 or hashlib.sha256(raw).hexdigest()!=digest:
            raise ValueError("Source size or hash mismatch")
        with Image.open(io.BytesIO(raw)) as im:
            if im.format not in ("PNG","JPEG") or im.width*im.height>12000000:
                raise ValueError("Unsupported image or exceeds 12 MP")
            dest=output/(ident+".png")
            im.convert("RGBA").save(dest)
        result.append(dict(id=ident,source=path.name,source_sha256=digest,output=dest.name,output_sha256=hashlib.sha256(dest.read_bytes()).hexdigest()))
    (output/"handoff.json").write_text(json.dumps({"collection_id":data["collection_id"],"assets":result},indent=2))
    return result

def main():
    p=argparse.ArgumentParser()
    p.add_argument("source")
    p.add_argument("output")
    a=p.parse_args()
    print(json.dumps(transfer(a.source,a.output),indent=2))

if __name__=="__main__":
    main()
