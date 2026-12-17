import argparse
import json
import os
from pathlib import Path
from renderer.social import export, PRESETS

def batch(source, output, presets, mode="fit", background="#ffffff", format="jpg"):
    source, output = Path(source).resolve(), Path(output).resolve()
    if format not in ("jpg","png") or mode not in ("fit","crop"):
        raise ValueError("Invalid export options")
    if not presets or len(set(presets)) != len(presets) or any(p not in PRESETS for p in presets):
        raise ValueError("Invalid presets")
    rows = json.loads((source/"manifest.json").read_text())
    jobs = [(r,(source/r["output"]).resolve()) for r in rows if r["status"]=="success"]
    if not jobs or len(jobs)*len(presets)>4500:
        raise ValueError("Expected 1–4500 exports")
    if any(not p.is_relative_to(source) or not p.is_file() for _,p in jobs):
        raise ValueError("Invalid source path")
    output.mkdir(parents=True,exist_ok=False)
    results=[]
    for preset in presets:
        folder=output/preset
        folder.mkdir()
        for index,(row,path) in enumerate(jobs,1):
            dest=folder/f"{index:04d}.{format}"
            item={"artwork":row.get("artwork"),"template":row.get("template"),"source":row["output"],"preset":preset,"output":str(dest.relative_to(output))}
            try:
                export(path,dest,preset,mode,background)
                item["status"]="success"
            except Exception as exc:
                dest.unlink(missing_ok=True)
                item.update(status="failed",error=str(exc))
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
    p.add_argument("--preset",action="append",choices=PRESETS,required=True)
    p.add_argument("--mode",choices=["fit","crop"],default="fit")
    p.add_argument("--background",default="#ffffff")
    p.add_argument("--format",choices=["jpg","png"],default="jpg")
    a=p.parse_args()
    raise SystemExit(int(any(r["status"]=="failed" for r in batch(a.source,a.output,a.preset,a.mode,a.background,a.format))))

if __name__=="__main__":
    main()
