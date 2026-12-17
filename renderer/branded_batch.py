import argparse
import json
import os
import tempfile
from pathlib import Path
from renderer.brands import operate as brands
from renderer.assets import operate as assets
from renderer.social import export, PRESETS
from renderer.overlay import compose

def run(database, brand, source, output, campaign="", logo=None, font=None, presets=None):
    source, output = Path(source).resolve(), Path(output).resolve()
    profile = brands(database,"get",ident=brand)
    presets = presets or profile["presets"]
    if not presets or len(set(presets))!=len(presets) or any(p not in PRESETS for p in presets):
        raise ValueError("Invalid presets")
    rows=json.loads((source/"manifest.json").read_text())
    jobs=[(r,(source/r["output"]).resolve()) for r in rows if r["status"]=="success"]
    if not jobs or len(jobs)*len(presets)>4500:
        raise ValueError("Expected 1–4500 exports")
    if any(not p.is_relative_to(source) or not p.is_file() for _,p in jobs):
        raise ValueError("Invalid source path")
    results=[]
    with tempfile.TemporaryDirectory() as tmp:
        root=Path(tmp)
        paths={}
        for kind,digest in (("logo",logo),("font",font)):
            if digest:
                path=root/(kind+".png" if kind=="logo" else "font.ttf")
                meta=assets(database,"extract",digest=digest,output=path)
                if meta["kind"]!=kind or meta["brand"] not in ("",brand):
                    raise ValueError("Asset type or brand mismatch")
                paths[kind]=path
        output.mkdir(parents=True,exist_ok=False)
        for preset in presets:
            folder=output/preset
            folder.mkdir()
            for i,(row,path) in enumerate(jobs,1):
                dest=folder/f"{i:04d}.png"
                item=dict(brand=brand,preset=preset,source=row["output"],artwork=row.get("artwork"),template=row.get("template"),output=str(dest.relative_to(output)),campaign=campaign,logo=logo,font=font)
                intermediate=root/"social.png"
                try:
                    export(path,intermediate,preset)
                    compose(intermediate,dest,profile,campaign=campaign,logo=paths.get("logo"),font=paths.get("font"))
                    item["status"]="success"
                except Exception as exc:
                    dest.unlink(missing_ok=True)
                    item.update(status="failed",error=str(exc))
                finally:
                    intermediate.unlink(missing_ok=True)
                results.append(item)
                print(json.dumps(item),flush=True)
                temp=output/"manifest.tmp"
                temp.write_text(json.dumps(results,indent=2))
                os.replace(temp,output/"manifest.json")
    return results

def main():
    p=argparse.ArgumentParser()
    p.add_argument("source")
    p.add_argument("output")
    p.add_argument("--database",required=True)
    p.add_argument("--brand",required=True)
    p.add_argument("--campaign",default="")
    p.add_argument("--logo")
    p.add_argument("--font")
    p.add_argument("--preset",dest="presets",action="append",choices=PRESETS)
    a=vars(p.parse_args())
    raise SystemExit(int(any(r["status"]=="failed" for r in run(**a))))

if __name__=="__main__":
    main()
