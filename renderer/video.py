import argparse
import os
import shutil
import subprocess
import tempfile
from pathlib import Path
from PIL import Image, ImageOps

def render(sources, output, seconds=3):
    output=Path(output)
    if output.suffix.lower()!=".mp4" or output.exists():
        raise ValueError("Choose a new MP4 output")
    if not 1<=len(sources)<=10 or not 1<=seconds<=6:
        raise ValueError("Use 1–10 images and 1–6 seconds per image")
    ffmpeg=shutil.which("ffmpeg")
    if not ffmpeg:
        raise RuntimeError("FFmpeg is required")
    with tempfile.TemporaryDirectory(dir=output.parent) as tmp:
        root=Path(tmp)
        for i,source in enumerate(sources):
            source=Path(source)
            if source.stat().st_size>30*1024*1024:
                raise ValueError("Image exceeds 30 MiB")
            with Image.open(source) as im:
                if im.format not in ("PNG","JPEG") or im.width*im.height>12000000:
                    raise ValueError("Invalid image or exceeds 12 MP")
                im=ImageOps.contain(ImageOps.exif_transpose(im).convert("RGBA"),(1080,1920),Image.Resampling.LANCZOS)
                frame=Image.new("RGB",(1080,1920),"white")
                frame.paste(im,((1080-im.width)//2,(1920-im.height)//2),im)
                frame.save(root/f"frame-{i:03d}.png")
        result=root/"video.mp4"
        subprocess.run([ffmpeg,"-nostdin","-hide_banner","-loglevel","error","-framerate",f"1/{seconds}","-i",str(root/"frame-%03d.png"),"-vf","fps=30,format=yuv420p","-c:v","libx264","-threads","2","-preset","fast","-crf","20","-an","-movflags","+faststart","-t",str(len(sources)*seconds),str(result)],check=True,timeout=180,stdin=subprocess.DEVNULL)
        os.link(result,output)
    return output

def main():
    p=argparse.ArgumentParser()
    p.add_argument("output")
    p.add_argument("sources",nargs="+")
    p.add_argument("--seconds",type=int,default=3)
    a=p.parse_args()
    print(render(a.sources,a.output,a.seconds))

if __name__=="__main__":
    main()
