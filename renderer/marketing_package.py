import argparse
import hashlib
import json
import shutil
import tempfile
import zipfile
from pathlib import Path
from renderer.social import PRESETS
from PIL import Image

def build(catalog, product_id, source, output, artwork, caption="", hashtags="", alt=""):
    catalog,source,output=Path(catalog),Path(source).resolve(),Path(output)
    if catalog.stat().st_size>64*1024*1024:
        raise ValueError("Catalog too large")
    data=json.loads(catalog.read_text())
    matches=[p for p in data["products"] if p["product_id"]==product_id]
    if len(matches)!=1:
        raise ValueError("Product ID must identify exactly one product")
    product=matches[0]
    manifest=source/"manifest.json"
    if manifest.stat().st_size>16*1024*1024:
        raise ValueError("Manifest too large")
    rows=json.loads(manifest.read_text())
    selected=[r for r in rows if r["status"]=="success" and r.get("artwork")==artwork and r.get("brand")==product["store"]]
    if not 1<=len(selected)<=100:
        raise ValueError("Expected 1–100 matching branded exports")
    if not alt.strip():
        raise ValueError("Provide reviewed alternative text")
    if any(len(v)>4000 for v in (caption,hashtags,alt)):
        raise ValueError("Marketing text too long")
    if output.exists():
        raise FileExistsError(output)
    with tempfile.TemporaryDirectory() as tmp:
        root=Path(tmp)
        files=[]
        total=0
        for i,row in enumerate(selected,1):
            preset=row["preset"]
            if preset not in PRESETS:
                raise ValueError("Unknown preset")
            src=(source/row["output"]).resolve()
            if not src.is_relative_to(source) or not src.is_file():
                raise ValueError("Invalid image path")
            size=src.stat().st_size
            total+=size
            if size>30*1024*1024 or total>512*1024*1024:
                raise ValueError("Package exceeds size limit")
            with Image.open(src) as im:
                if im.format!="PNG" or im.size!=tuple(PRESETS[preset]):
                    raise ValueError("Invalid export image")
                im.verify()
            dest=root/preset.split("-")[0]/f"{preset}-{i:03d}.png"
            dest.parent.mkdir(exist_ok=True)
            shutil.copyfile(src,dest)
            files.append(dict(path=dest.relative_to(root).as_posix(),sha256=hashlib.sha256(dest.read_bytes()).hexdigest(),preset=preset,alt_text=alt))
        (root/"product.json").write_text(json.dumps(product,ensure_ascii=False,indent=2),encoding="utf-8")
        (root/"captions.txt").write_text((caption or product["title"])+"\n"+product["url"]+"\n",encoding="utf-8")
        (root/"hashtags.txt").write_text(hashtags+"\n",encoding="utf-8")
        (root/"alt-text.txt").write_text(alt+"\n",encoding="utf-8")
        (root/"manifest.json").write_text(json.dumps(dict(schema_version=1,product_id=product_id,store=product["store"],artwork=artwork,files=files),indent=2))
        with output.open("xb") as target:
            with zipfile.ZipFile(target,"w",compression=zipfile.ZIP_DEFLATED) as z:
                for p in sorted(root.rglob("*")):
                    if p.is_file():
                        z.write(p,p.relative_to(root).as_posix())
    return files

def main():
    p=argparse.ArgumentParser()
    for name in ("catalog","product_id","source","output"):
        p.add_argument(name)
    p.add_argument("--artwork",required=True)
    p.add_argument("--caption",default="")
    p.add_argument("--hashtags",default="")
    p.add_argument("--alt",required=True)
    print(json.dumps(build(**vars(p.parse_args())),indent=2))

if __name__=="__main__":
    main()
