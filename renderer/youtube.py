import argparse
import hashlib
import json
import math
import re
import zipfile
from urllib.parse import urlsplit
from renderer.publishing import validate

PROFILES=("youtube-shorts","youtube-landscape")

def plan(package,channel,preset="youtube-shorts",privacy="private",audience="unspecified"):
    if not re.fullmatch(r"UC[A-Za-z0-9_-]{22}",channel):
        raise ValueError("Expected YouTube channel ID")
    if preset not in PROFILES or privacy not in ("private","unlisted","public") or audience not in ("unspecified","made-for-kids","not-made-for-kids"):
        raise ValueError("Invalid publishing settings")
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
            raise ValueError("Expected one matching video")
        row=rows[0]
        duration=float(row["duration"])
        if not math.isfinite(duration) or not 0<duration<=66 or not row["path"].endswith(".mp4"):
            raise ValueError("Invalid video metadata")
        thumb=row["thumbnail"]
        if not thumb.endswith(".jpg") or z.getinfo(thumb).file_size>10*1024*1024:
            raise ValueError("Invalid thumbnail")
        with z.open(thumb) as f:
            if hashlib.file_digest(f,"sha256").hexdigest()!=row["thumbnail_sha256"]:
                raise ValueError("Thumbnail checksum mismatch")
        url=product["url"]
        u=urlsplit(url)
        if u.scheme!="https" or not u.hostname or u.username or u.password or len(url)>2048:
            raise ValueError("Invalid product URL")
        title=product["title"].strip()
        description=read("captions.txt").strip()
        if url not in description.splitlines(): description+="\n"+url
        tags=list(dict.fromkeys(t.lstrip("#") for t in read("hashtags.txt").split() if t.lstrip("#")))
        if not title or len(title)>100 or len(description.encode("utf-8"))>5000 or sum(len(t)+1 for t in tags)>400:
            raise ValueError("Review metadata lengths")
        license_note=row.get("audio_license")
        if license_note is not None and (not isinstance(license_note,str) or not license_note.strip() or len(license_note)>1000):
            raise ValueError("Invalid audio license")
        result=dict(schema_version=1,platform="youtube",mode="dry-run",network_enabled=False,channel_id=channel,preset=preset,package_sha256=checksum,metadata=dict(title=title,description=description,tags=tags,privacy=privacy,audience=audience),media=dict(path=row["path"],sha256=row["sha256"],duration=duration,audio_license=license_note),thumbnail=dict(path=thumb,sha256=row["thumbnail_sha256"]),alt_text=read("alt-text.txt").strip())
    if validate(package)!=checksum: raise ValueError("Package changed")
    return result

def main():
    p=argparse.ArgumentParser()
    p.add_argument("package")
    p.add_argument("--channel",required=True)
    p.add_argument("--preset",choices=PROFILES,default="youtube-shorts")
    p.add_argument("--privacy",choices=("private","unlisted","public"),default="private")
    p.add_argument("--audience",choices=("unspecified","made-for-kids","not-made-for-kids"),default="unspecified")
    print(json.dumps(plan(**vars(p.parse_args())),ensure_ascii=False,indent=2))

if __name__=="__main__":
    main()
