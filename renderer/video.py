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

TRANSITIONS = {"cut": None, "crossfade": "fade", "fade-black": "fadeblack", "fade-white": "fadewhite", "slide-left": "slideleft", "slide-right": "slideright", "slide-up": "slideup", "slide-down": "slidedown", "dissolve": "dissolve", "wipe": "wipeleft"}

def transition_graph(count, seconds, transition, duration, vf):
    if transition not in TRANSITIONS:
        raise ValueError("Invalid transition")
    if count < 2 or transition == "cut":
        return None
    if not 0.1 <= duration <= min(1.5, seconds/2):
        raise ValueError("Invalid transition or duration")
    duration = round(duration*30)/30
    parts = [f"[{i}:v]{vf},trim=duration={seconds},setpts=PTS-STARTPTS,setsar=1,settb=1/30,format=yuv444p[v{i}]" for i in range(count)]
    previous = "v0"
    for i in range(1,count):
        label = f"x{i}"
        offset = i*(seconds-duration)
        parts.append(f"[{previous}][v{i}]xfade=transition={TRANSITIONS[transition]}:duration={duration:.9f}:offset={offset:.9f}[{label}]")
        previous = label
    parts.append(f"[{previous}]format=yuv420p[out]")
    return ";".join(parts)

def render(sources, output, seconds=3, profile="tiktok", mode="fit", background="#ffffff", motion="static", strength=0.12, transition="cut", transition_seconds=0.4, title="", campaign="", cta="", website="", text_color="#ffffff", font=None, text_fade=0.3, logo=None, logo_position="top-right", logo_opacity=0.8, end_seconds=0, qr_url="", audio=None, audio_license="", audio_volume=0.25, audio_fade=0.5, audio_loop=True):
    import re
    if not isinstance(end_seconds,int) or not 0<=end_seconds<=5 or (qr_url and not end_seconds):
        raise ValueError("Invalid end card duration")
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
    graph = transition_graph(len(sources), seconds, transition, transition_seconds, vf)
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
        command=[ffmpeg,"-nostdin","-hide_banner","-loglevel","error"]
        if graph:
            for i in range(len(sources)):
                command += ["-threads","1","-framerate",f"1/{seconds}","-i",str(root/f"frame-{i:03d}.png")]
            # A single still needs explicit repetition for the static filter.
            if motion=="static":
                graph=graph.replace("fps=30,format=yuv420p,trim",f"tpad=stop_mode=clone:stop_duration={seconds},fps=30,format=yuv420p,trim")
            command += ["-filter_complex_threads","1","-filter_complex",graph,"-map","[out]"]
        else:
            command += ["-framerate",f"1/{seconds}","-i",str(root/"frame-%03d.png"),"-filter_threads","1","-vf",vf]
        command += ["-c:v","libx264","-threads","2","-preset","fast","-crf","20","-an","-movflags","+faststart","-t",str(len(sources)*seconds),str(result)]
        subprocess.run(command,check=True,timeout=180,stdin=subprocess.DEVNULL)
        if any((title,campaign,cta,website,logo)):
            from renderer.video_text import layer
            if not 0 <= text_fade <= 0.5:
                raise ValueError("Invalid text fade")
            overlay=root/"text.png"
            layer(overlay,width,height,title,campaign,cta,website,text_color,font)
            if logo:
                from renderer.video_brand import watermark
                with Image.open(overlay) as im:
                    canvas=im.convert("RGBA")
                watermark(canvas,logo,logo_position,logo_opacity)
                canvas.save(overlay)
            duration=len(sources)*seconds-(len(sources)-1)*round(transition_seconds*30)/30 if graph else len(sources)*seconds
            filter_graph="[1:v]format=rgba"
            if text_fade:
                filter_graph+=f",fade=t=in:st=0:d={text_fade}:alpha=1,fade=t=out:st={duration-text_fade}:d={text_fade}:alpha=1"
            filter_graph+="[text];[0:v][text]overlay=shortest=1,format=yuv420p[out]"
            branded=root/"branded.mp4"
            subprocess.run([ffmpeg,"-nostdin","-loglevel","error","-i",str(result),"-loop","1","-framerate","30","-i",str(overlay),"-filter_complex_threads","1","-filter_complex",filter_graph,"-map","[out]","-c:v","libx264","-threads","2","-preset","fast","-crf","20","-an","-movflags","+faststart","-t",str(duration),str(branded)],check=True,timeout=180,stdin=subprocess.DEVNULL)
            result=branded
        if end_seconds:
            from renderer.video_brand import end_card
            card=root/"end.png"
            end_card(card,width,height,logo,website,cta or "Shop now",qr_url,color=text_color,font=font)
            final=root/"final.mp4"
            subprocess.run([ffmpeg,"-nostdin","-loglevel","error","-i",str(result),"-loop","1","-framerate","30","-i",str(card),"-filter_complex_threads","1","-filter_complex",f"[0:v]setsar=1,setpts=PTS-STARTPTS[a];[1:v]trim=duration={end_seconds},setsar=1,format=yuv420p,fade=t=in:d=0.3,setpts=PTS-STARTPTS[b];[a][b]concat=n=2:v=1:a=0[out]","-map","[out]","-c:v","libx264","-threads","2","-preset","fast","-crf","20","-movflags","+faststart",str(final)],check=True,timeout=180,stdin=subprocess.DEVNULL)
            result=final
        if audio:
            from renderer.video_audio import attach
            soundtrack=root/"soundtrack.mp4"
            attach(result,audio,soundtrack,audio_license,audio_volume,audio_fade,audio_loop)
            result=soundtrack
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
    p.add_argument("--transition",choices=TRANSITIONS,default="cut")
    p.add_argument("--transition-seconds",type=float,default=0.4)
    for field in ("title","campaign","cta","website"):
        p.add_argument("--"+field,default="")
    p.add_argument("--text-color",default="#ffffff")
    p.add_argument("--font")
    p.add_argument("--text-fade",type=float,default=0.3)
    p.add_argument("--logo")
    p.add_argument("--logo-position",default="top-right")
    p.add_argument("--logo-opacity",type=float,default=0.8)
    p.add_argument("--end-seconds",type=int,default=0)
    p.add_argument("--qr-url",default="")
    p.add_argument("--audio")
    p.add_argument("--audio-license",default="")
    p.add_argument("--audio-volume",type=float,default=0.25)
    p.add_argument("--audio-fade",type=float,default=0.5)
    p.add_argument("--no-audio-loop",action="store_true")
    a=p.parse_args()
    print(render(a.sources,a.output,a.seconds,a.profile,a.mode,a.background,a.motion,a.strength,a.transition,a.transition_seconds,a.title,a.campaign,a.cta,a.website,a.text_color,a.font,a.text_fade,a.logo,a.logo_position,a.logo_opacity,a.end_seconds,a.qr_url,a.audio,a.audio_license,a.audio_volume,a.audio_fade,not a.no_audio_loop))

if __name__=="__main__":
    main()
