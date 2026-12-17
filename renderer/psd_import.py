import argparse
import json
from pathlib import Path
from psd_tools import PSDImage

def inspect(source, output, preview_only=False):
    source, output=Path(source),Path(output)
    if source.suffix.lower()!=".psd" or source.stat().st_size>100*1024*1024:
        raise ValueError("Expected PSD up to 100 MiB")
    with source.open("rb") as f:
        header=f.read(26)
    if len(header)!=26 or header[:6]!=b"8BPS\x00\x01":
        raise ValueError("Invalid PSD header")
    h=int.from_bytes(header[14:18],"big")
    w=int.from_bytes(header[18:22],"big")
    if not w or not h or w*h>12000000:
        raise ValueError("PSD exceeds 12 MP")
    psd=PSDImage.open(source)
    layers=list(psd.descendants())
    if len(layers)>100:
        raise ValueError("Too many layers")
    output.mkdir(parents=True,exist_ok=False)
    report={"schema_version":1,"width":w,"height":h,"layers":[],"warnings":["PSD effects and Smart Object transformations are not guaranteed to match Photoshop."]}
    preview=psd.composite()
    if preview is not None:
        preview.convert("RGBA").save(output/"base.png")
        report["base"]="base.png"
    for i,layer in enumerate(layers):
        bbox=list(layer.bbox)
        item={"index":i,"name":layer.name,"kind":layer.kind,"visible":layer.is_visible(),"bbox":bbox,"smart_object":layer.kind=="smartobject","has_mask":layer.has_mask()}
        report["layers"].append(item)
        if preview_only or layer.is_group():
            continue
        if (bbox[2]-bbox[0])*(bbox[3]-bbox[1])>12000000:
            item["warning"]="Layer exceeds pixel limit"
            continue
        try:
            image=layer.composite()
            if image is not None:
                name=f"layer-{i:03d}.png"
                image.convert("RGBA").save(output/name)
                item["image"]=name
        except Exception:
            item["warning"]="Layer could not be composited"
    (output/"inspection.json").write_text(json.dumps(report,indent=2))
    return report

def main():
    p=argparse.ArgumentParser()
    p.add_argument("source")
    p.add_argument("output")
    p.add_argument("--preview-only",action="store_true")
    a=p.parse_args()
    print(json.dumps(inspect(a.source,a.output,a.preview_only),indent=2))

if __name__=="__main__":
    main()
