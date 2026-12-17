import argparse
import os
import shutil
import subprocess
import tempfile
from pathlib import Path
from PIL import Image, ImageOps

PROFILES = {
    "tiktok": (1080, 1920),
    "youtube-shorts": (1080, 1920),
    "instagram-reels": (1080, 1920),
    "facebook-reels": (1080, 1920),
    "pinterest-video": (1000, 1500),
    "instagram-feed": (1080, 1350),
    "square": (1080, 1080),
    "youtube-landscape": (1920, 1080),
}

MOTIONS = ("static", "zoom-in", "zoom-out", "pan-left", "pan-right", "pan-up", "pan-down", "ken-burns")

def motion_filter(motion, seconds, width, height, strength=0.12):
    if motion not in MOTIONS or not 0.02 <= strength <= 0.25:
        raise ValueError("Invalid motion or strength")
    if motion == "static":
        return "fps=30,format=yuv420p"
    frames = seconds * 30
    t = f"(on-{frames}*floor(on/{frames}))/{frames-1}"
    z = f"1+{strength}*({t})" if motion in ("zoom-in","ken-burns") else f"1+{strength}*(1-({t}))" if motion=="zoom-out" else str(1+strength)
    x, y = "(iw-iw/zoom)/2", "(ih-ih/zoom)/2"
    if motion in ("pan-left","pan-right","ken-burns"):
        x = f"(iw-iw/zoom)*({t})" if motion!="pan-left" else f"(iw-iw/zoom)*(1-({t}))"
    if motion in ("pan-up","pan-down"):
        y = f"(ih-ih/zoom)*({t})" if motion=="pan-down" else f"(ih-ih/zoom)*(1-({t}))"
    return f"scale={width*2}:{height*2}:flags=lanczos,zoompan=z='{z}':x='{x}':y='{y}':d={frames}:s={width}x{height}:fps=30,format=yuv420p"

def render(sources, output, seconds=3, profile="tiktok", mode="fit", background="#ffffff", motion="static", strength=0.12):
    import re
    if profile not in PROFILES or mode not in ("fit", "crop") or not re.fullmatch(r"#[0-9a-fA-F]{6}", background):
        raise ValueError("Invalid profile, mode or background")
    width, height = PROFILES[profile]
    if not isinstance(seconds,int) or not 1<=seconds<=6:
        raise ValueError('Invalid duration')
    vf = motion_filter(motion, seconds, width, height, strength)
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
                resize = ImageOps.contain if mode == "fit" else ImageOps.fit
                im=resize(ImageOps.exif_transpose(im).convert("RGBA"),(width,height),Image.Resampling.LANCZOS)
                frame=Image.new("RGB",(width,height),background)
                frame.paste(im,((width-im.width)//2,(height-im.height)//2),im)
                frame.save(root/f"frame-{i:03d}.png")
        result=root/"video.mp4"
        subprocess.run([ffmpeg,"-nostdin","-hide_banner","-loglevel","error","-framerate",f"1/{seconds}","-i",str(root/"frame-%03d.png"),"-filter_threads","1","-vf",vf,"-c:v","libx264","-threads","2","-preset","fast","-crf","20","-an","-movflags","+faststart","-t",str(len(sources)*seconds),str(result)],check=True,timeout=180,stdin=subprocess.DEVNULL)
        os.link(result,output)
    return output

def main():
    p=argparse.ArgumentParser()
    p.add_argument("output")
    p.add_argument("sources",nargs="+")
    p.add_argument("--seconds",type=int,default=3)
    p.add_argument("--profile",choices=PROFILES,default="tiktok")
    p.add_argument("--mode",choices=("fit","crop"),default="fit")
    p.add_argument("--background",default="#ffffff")
    p.add_argument("--motion",choices=MOTIONS,default="static")
    p.add_argument("--strength",type=float,default=0.12)
    a=p.parse_args()
    print(render(a.sources,a.output,a.seconds,a.profile,a.mode,a.background,a.motion,a.strength))

if __name__=="__main__":
    main()
