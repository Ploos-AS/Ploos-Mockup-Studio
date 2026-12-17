import argparse
import hashlib
import json
import os
import tempfile
from pathlib import Path
from renderer.video import PROFILES, MOTIONS, TRANSITIONS, render
from renderer.brands import operate as brands
from renderer.assets import operate as assets

def run(source, output, database, brand, presets, campaign="", seconds=3, motion="static", transition="cut", logo=None, font=None, audio=None, audio_license="", end_seconds=0):
    source,output=Path(source).resolve(),Path(output).resolve()
    profile=brands(database,"get",ident=brand)
    if not presets or len(set(presets))!=len(presets) or any(p not in PROFILES for p in presets):
        raise ValueError("Invalid video profiles")
    manifest=source/"manifest.json"
    if manifest.stat().st_size>16*1024*1024:
        raise ValueError("Manifest too large")
    rows=json.loads(manifest.read_text())
    if not isinstance(rows,list) or len(rows)>5000:
        raise ValueError("Invalid manifest")
    groups={}
    for row in rows:
        if row.get("status")!="success": continue
        artwork=row.get("artwork")
        if not isinstance(artwork,str) or not artwork or len(artwork)>500:
            raise ValueError("Missing artwork identity")
        if row.get("brand",brand)!=brand:
            raise ValueError("Brand mismatch")
        path=(source/row["output"]).resolve()
        if not path.is_relative_to(source) or not path.is_file():
            raise ValueError("Invalid source path")
        group=groups.setdefault(artwork,[])
        if path not in group: group.append(path)
    if not groups or len(groups)*len(presets)>100 or any(len(g)>10 for g in groups.values()):
        raise ValueError("Expected 1–100 exports and at most 10 images per artwork")
    if audio and (not audio_license.strip() or len(audio_license)>1000):
        raise ValueError("Audio license required")
    results=[]
    with tempfile.TemporaryDirectory() as tmp:
        paths={}
        for kind,digest in (("logo",logo),("font",font)):
            if digest:
                path=Path(tmp)/("logo.png" if kind=="logo" else "font.ttf")
                meta=assets(database,"extract",digest=digest,output=path)
                if meta["kind"]!=kind or meta["brand"] not in ("",brand):
                    raise ValueError("Asset type or brand mismatch")
                paths[kind]=path
        output.mkdir(parents=True,exist_ok=False)
        for preset in presets:
            folder=output/preset
            folder.mkdir()
            for i,(artwork,images) in enumerate(groups.items(),1):
                dest=folder/f"{i:04d}.mp4"
                item=dict(brand=brand,preset=preset,artwork=artwork,sources=[str(p.relative_to(source)) for p in images],output=str(dest.relative_to(output)),campaign=campaign,audio_license=audio_license if audio else None,logo=logo,font=font)
                try:
                    render(images,dest,seconds=seconds,profile=preset,motion=motion,transition=transition,campaign=campaign,website=profile["url"],text_color=profile.get("colors",{}).get("text","#ffffff"),logo=paths.get("logo"),font=paths.get("font"),audio=audio,audio_license=audio_license,end_seconds=end_seconds)
                    with dest.open("rb") as stream:
                        item["sha256"]=hashlib.file_digest(stream,"sha256").hexdigest()
                    item["status"]="success"
                except Exception as exc:
                    dest.unlink(missing_ok=True)
                    item.update(status="failed",error=str(exc))
                results.append(item)
                temp=output/"manifest.tmp"
                temp.write_text(json.dumps(results,indent=2))
                os.replace(temp,output/"manifest.json")
                print(json.dumps(item),flush=True)
    return results

def main():
    p=argparse.ArgumentParser()
    p.add_argument("source")
    p.add_argument("output")
    p.add_argument("--database",required=True)
    p.add_argument("--brand",required=True)
    p.add_argument("--preset",dest="presets",action="append",choices=PROFILES,required=True)
    p.add_argument("--campaign",default="")
    p.add_argument("--seconds",type=int,default=3)
    p.add_argument("--motion",choices=MOTIONS,default="static")
    p.add_argument("--transition",choices=TRANSITIONS,default="cut")
    p.add_argument("--logo")
    p.add_argument("--font")
    p.add_argument("--audio")
    p.add_argument("--audio-license",default="")
    p.add_argument("--end-seconds",type=int,default=0)
    raise SystemExit(int(any(r["status"]=="failed" for r in run(**vars(p.parse_args())))))

if __name__=="__main__":
    main()
