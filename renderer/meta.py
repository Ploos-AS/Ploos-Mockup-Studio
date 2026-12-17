import json
import re
import zipfile
from urllib.parse import urlsplit
from renderer.publishing import validate

def prepare(package,account,preset,allowed):
    if not re.fullmatch(r"[0-9]{1,40}",account):
        raise ValueError("Expected numeric Meta account ID")
    if preset not in allowed:
        raise ValueError("Unsupported export profile")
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
            raise ValueError("Expected exactly one matching export")
        row=rows[0]
        kind=allowed[preset]
        if not row["path"].lower().endswith(".png" if kind=="image" else ".mp4"):
            raise ValueError("Unexpected media type")
        url=product["url"]
        u=urlsplit(url)
        if u.scheme!="https" or not u.hostname or u.username or u.password or len(url)>2048:
            raise ValueError("Invalid product URL")
        caption=read("captions.txt").strip()
        tags=read("hashtags.txt").strip()
        if url not in caption.splitlines():
            caption+="\n"+url
        if tags:
            caption+="\n"+tags
        alt=read("alt-text.txt").strip()
        if not caption.strip() or len(caption)>2200 or not alt or len(alt)>1000:
            raise ValueError("Review caption and alternative text")
        media=dict(path=row["path"],sha256=row["sha256"],kind=kind,audio_license=row.get("audio_license"))
    if validate(package)!=checksum:
        raise ValueError("Package changed")
    return dict(schema_version=1,mode="dry-run",network_enabled=False,package_sha256=checksum,account_id=account,preset=preset,caption=caption,alt_text=alt,product_url=url,media=media)
