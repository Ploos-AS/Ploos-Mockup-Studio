import argparse
import json
import math
import re
import zipfile
from urllib.parse import urlsplit
from renderer.publishing import validate

def plan(package,account,privacy="private",commercial="unspecified",ai="unspecified",comments=False,duet=False,stitch=False):
    if not re.fullmatch(r"[A-Za-z0-9_-]{1,120}",account):
        raise ValueError("Invalid local account reference")
    if privacy not in ("private","friends","followers","public") or commercial not in ("unspecified","none","own-brand","third-party","both") or ai not in ("unspecified","yes","no"):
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
        rows=[r for r in manifest["files"] if r.get("preset")=="tiktok"]
        if len(rows)!=1:
            raise ValueError("Expected one TikTok video export")
        row=rows[0]
        duration=float(row["duration"])
        if not math.isfinite(duration) or not 0<duration<=66 or not row["path"].lower().endswith(".mp4"):
            raise ValueError("Invalid video metadata")
        url=product["url"]
        u=urlsplit(url)
        if u.scheme!="https" or not u.hostname or u.username or u.password or len(url)>2048:
            raise ValueError("Invalid product URL")
        caption=read("captions.txt").strip()
        tags=read("hashtags.txt").strip()
        if tags: caption+="\n"+tags
        if not caption.strip() or len(caption)>2200:
            raise ValueError("Review caption length")
        license_note=row.get("audio_license")
        if license_note is not None and (not isinstance(license_note,str) or not license_note.strip() or len(license_note)>1000):
            raise ValueError("Invalid audio license")
        result=dict(schema_version=1,platform="tiktok",mode="dry-run",network_enabled=False,account_ref=account,preset="tiktok",package_sha256=checksum,caption=caption,product_url=url,alt_text=read("alt-text.txt").strip(),settings=dict(privacy=privacy,commercial=commercial,ai_generated=ai,comments=comments,duet=duet,stitch=stitch),media=dict(path=row["path"],sha256=row["sha256"],duration=duration,audio_license=license_note),review_required=True)
    if validate(package)!=checksum:
        raise ValueError("Package changed")
    return result

def main():
    p=argparse.ArgumentParser()
    p.add_argument("package")
    p.add_argument("--account",required=True)
    p.add_argument("--privacy",choices=("private","friends","followers","public"),default="private")
    p.add_argument("--commercial",choices=("unspecified","none","own-brand","third-party","both"),default="unspecified")
    p.add_argument("--ai",choices=("unspecified","yes","no"),default="unspecified")
    for name in ("comments","duet","stitch"):
        p.add_argument("--"+name,action="store_true")
    print(json.dumps(plan(**vars(p.parse_args())),ensure_ascii=False,indent=2))

if __name__=="__main__":
    main()
