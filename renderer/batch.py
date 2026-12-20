import argparse
import json
import os
import re
import sqlite3
import tempfile
from pathlib import Path
from renderer.templates import render_template
from renderer.library import require_active_reference

def batch(database, artwork_dir, output, ids):
    artwork_dir, output = Path(artwork_dir), Path(output)
    artworks = sorted(p for p in artwork_dir.iterdir() if p.is_file() and p.suffix.lower()==".png")
    if not artworks or not ids or len(set(ids)) != len(ids) or len(artworks)*len(ids)>500:
        raise ValueError("Batch must contain 1–500 unique render jobs")
    if any(not re.fullmatch(r"[A-Za-z0-9_-]{1,80}", i) for i in ids):
        raise ValueError("Invalid template ID")
    with sqlite3.connect(Path(database).resolve().as_uri()+"?mode=ro",uri=True) as db:
        for ident in ids:
            if db.execute("SELECT 1 FROM templates WHERE id=?",(ident,)).fetchone() is None:
                raise ValueError("Unknown template: "+ident)
        output.mkdir(parents=True,exist_ok=False)
        results=[]
        for ident in ids:
            manifest, image = db.execute("SELECT manifest,image FROM templates WHERE id=?",(ident,)).fetchone()
            folder=output/ident
            folder.mkdir()
            with tempfile.TemporaryDirectory() as tmp:
                root=Path(tmp)
                cfg=json.loads(manifest)
                cfg["assets"]={"base":"base.png"}
                (root/"base.png").write_bytes(image)
                (root/"template.json").write_text(json.dumps(cfg))
                for index,art in enumerate(artworks,1):
                    dest=folder/f"{index:04d}.png"
                    item={"template":ident,"artwork":art.name,"output":str(dest.relative_to(output))}
                    try:
                        require_active_reference(db, cfg)
                        render_template(root/"template.json",art,dest)
                        item["status"]="success"
                    except Exception as exc:
                        dest.unlink(missing_ok=True)
                        item["status"]="failed"
                        item["error"]=str(exc)
                    results.append(item)
                    print(json.dumps(item),flush=True)
                    temp=output/"manifest.tmp"
                    temp.write_text(json.dumps(results,indent=2))
                    os.replace(temp,output/"manifest.json")
        return results

def main():
    p=argparse.ArgumentParser(description="Batch render stored mockup templates")
    p.add_argument("--database",required=True)
    p.add_argument("--artwork-dir",required=True)
    p.add_argument("--output",required=True)
    p.add_argument("--template",action="append",required=True)
    a=p.parse_args()
    results=batch(a.database,a.artwork_dir,a.output,a.template)
    raise SystemExit(int(any(r["status"]=="failed" for r in results)))

if __name__=="__main__":
    main()
