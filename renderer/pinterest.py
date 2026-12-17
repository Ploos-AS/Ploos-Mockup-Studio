import argparse
import hashlib
import json
import re
import zipfile
from urllib.parse import urlsplit
from renderer.publishing import validate

def plan(package,board,preset="pinterest-pin"):
    if not re.fullmatch(r"[0-9]{1,40}",board):
        raise ValueError("Expected Pinterest board ID")
    if preset not in ("pinterest-pin","pinterest-square","pinterest-video"):
        raise ValueError("Invalid Pinterest preset")
    checksum=validate(package)
    with zipfile.ZipFile(package) as z:
        def read(name,limit=65536):
            if z.getinfo(name).file_size>limit:
                raise ValueError("Metadata too large")
            return z.read(name).decode("utf-8")
        manifest=json.loads(read("manifest.json",1024*1024))
        product=json.loads(read("product.json"))
        if product["product_id"]!=manifest["product_id"] or product["store"]!=manifest["store"]:
            raise ValueError("Product identity mismatch")
        rows=[r for r in manifest["files"] if r.get("preset")==preset]
        if len(rows)!=1:
            raise ValueError("Select a package with exactly one matching export")
        row=rows[0]
        video=preset=="pinterest-video"
        if not row["path"].lower().endswith(".mp4" if video else ".png"):
            raise ValueError("Unexpected media type")
        url=product["url"]
        u=urlsplit(url)
        if u.scheme!="https" or not u.hostname or u.username or u.password or len(url)>2048:
            raise ValueError("Invalid product URL")
        title=product["title"].strip()
        description=read("captions.txt").strip()
        tags=read("hashtags.txt").strip()
        if tags: description+="\n"+tags
        alt=read("alt-text.txt").strip()
        if not title or len(title)>100 or len(description)>800 or not alt or len(alt)>500:
            raise ValueError("Review Pinterest text lengths")
        if video and row.get("audio_license") is not None and not str(row["audio_license"]).strip():
            raise ValueError("Invalid audio license metadata")
        payload=dict(board_id=board,title=title,description=description,alt_text=alt,link=url)
        media=dict(path=row["path"],sha256=row["sha256"],kind="video" if video else "image",audio_license=row.get("audio_license"))
    if validate(package)!=checksum:
        raise ValueError("Package changed")
    return dict(schema_version=1,platform="pinterest",mode="dry-run",package_sha256=checksum,preset=preset,payload=payload,media=media,network_enabled=False)

def main():
    p=argparse.ArgumentParser()
    p.add_argument("package")
    p.add_argument("--board",required=True)
    p.add_argument("--preset",default="pinterest-pin",choices=("pinterest-pin","pinterest-square","pinterest-video"))
    print(json.dumps(plan(**vars(p.parse_args())),ensure_ascii=False,indent=2))

if __name__=="__main__":
    main()
