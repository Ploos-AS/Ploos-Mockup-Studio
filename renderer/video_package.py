import argparse
import hashlib
import json
import os
import shutil
import subprocess
import tempfile
import zipfile
from pathlib import Path
from renderer.video import PROFILES

def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream,"sha256").hexdigest()

def build(catalog,product_id,source,output,artwork,caption="",hashtags="",alt=""):
    catalog,source,output=Path(catalog),Path(source).resolve(),Path(output)
    manifest=source/"manifest.json"
    if catalog.stat().st_size>64*1024*1024 or manifest.stat().st_size>16*1024*1024:
        raise ValueError("Input metadata too large")
    matches=[p for p in json.loads(catalog.read_text())["products"] if p["product_id"]==product_id]
    if len(matches)!=1 or not alt.strip() or any(len(v)>4000 for v in (caption,hashtags,alt)):
        raise ValueError("Unique product and reviewed marketing text required")
    product=matches[0]
    rows=[r for r in json.loads(manifest.read_text()) if r["status"]=="success" and r.get("artwork")==artwork and r.get("brand")==product["store"]]
    if not 1<=len(rows)<=len(PROFILES) or len({r["preset"] for r in rows})!=len(rows):
        raise ValueError("Expected unique matching video profiles")
    if output.suffix.lower()!=".zip" or output.exists():
        raise ValueError("Choose new ZIP output")
    ffmpeg,probe=shutil.which("ffmpeg"),shutil.which("ffprobe")
    if not ffmpeg or not probe:
        raise RuntimeError("FFmpeg required")
    with tempfile.TemporaryDirectory(dir=output.parent) as tmp:
        root=Path(tmp)
        archive=root/"package.zip"
        files=[]
        total=0
        with zipfile.ZipFile(archive,"w",compression=zipfile.ZIP_STORED) as z:
            for row in rows:
                preset=row["preset"]
                src=(source/row["output"]).resolve()
                if preset not in PROFILES or not src.is_relative_to(source) or not src.is_file() or src.suffix.lower()!=".mp4":
                    raise ValueError("Invalid video export")
                size=src.stat().st_size
                total+=size
                if size>100*1024*1024 or total>512*1024*1024:
                    raise ValueError("Package size limit exceeded")
                local=root/"video.mp4"
                shutil.copyfile(src,local)
                checksum=digest(local)
                if checksum!=row.get("sha256"):
                    raise ValueError("Video checksum mismatch")
                info=json.loads(subprocess.check_output([probe,"-v","error","-protocol_whitelist","file,pipe","-show_streams","-show_format","-of","json",str(local)],timeout=15))
                videos=[s for s in info["streams"] if s["codec_type"]=="video"]
                audio=[s for s in info["streams"] if s["codec_type"]=="audio"]
                duration=float(info["format"]["duration"])
                if "mp4" not in info["format"]["format_name"].split(",") or len(videos)!=1 or videos[0]["codec_name"]!="h264" or (videos[0]["width"],videos[0]["height"])!=PROFILES[preset] or not 0<duration<=66:
                    raise ValueError("Invalid video profile")
                license_note=row.get("audio_license")
                if audio and (len(audio)!=1 or audio[0]["codec_name"]!="aac" or not isinstance(license_note,str) or not license_note.strip() or len(license_note)>1000):
                    raise ValueError("Audio license or codec invalid")
                thumb=root/"thumbnail.jpg"
                subprocess.run([ffmpeg,"-nostdin","-v","error","-y","-protocol_whitelist","file,pipe","-ss",str(min(duration/2,1)),"-i",str(local),"-frames:v","1","-q:v","3",str(thumb)],check=True,timeout=30)
                name=f"{preset}/video.mp4"
                thumbnail=f"thumbnails/{preset}.jpg"
                z.write(local,name)
                z.write(thumb,thumbnail)
                files.append(dict(preset=preset,path=name,sha256=checksum,thumbnail=thumbnail,thumbnail_sha256=digest(thumb),duration=duration,audio_license=license_note if audio else None))
            z.writestr("product.json",json.dumps(product,ensure_ascii=False,indent=2))
            z.writestr("captions.txt",(caption or product["title"])+"\n"+product["url"]+"\n")
            z.writestr("hashtags.txt",hashtags+"\n")
            z.writestr("alt-text.txt",alt+"\n")
            z.writestr("audio-license.json",json.dumps({f["preset"]:f["audio_license"] for f in files},indent=2))
            z.writestr("manifest.json",json.dumps(dict(schema_version=1,product_id=product_id,store=product["store"],artwork=artwork,files=files,alt_text=alt),indent=2))
        os.link(archive,output)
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
