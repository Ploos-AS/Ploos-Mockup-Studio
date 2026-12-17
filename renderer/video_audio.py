import json
import shutil
import subprocess
from pathlib import Path

def attach(video, audio, output, license_note, volume=0.25, fade=0.5, loop=True):
    video,audio,output=map(Path,(video,audio,output))
    if not license_note.strip() or len(license_note)>1000:
        raise ValueError("Audio license metadata required")
    if not 0<=volume<=1 or not 0<=fade<=2:
        raise ValueError("Invalid audio settings")
    if audio.suffix.lower() not in (".mp3",".wav",".ogg") or not audio.is_file() or audio.stat().st_size>50*1024*1024:
        raise ValueError("Invalid audio file")
    if output.exists():
        raise ValueError("Output exists")
    ffmpeg,probe=shutil.which("ffmpeg"),shutil.which("ffprobe")
    if not ffmpeg or not probe:
        raise RuntimeError("FFmpeg and ffprobe required")
    def inspect(path):
        return json.loads(subprocess.check_output([probe,"-v","error","-protocol_whitelist","file,pipe","-show_streams","-show_format","-of","json",str(path.resolve())],timeout=15))
    info=inspect(audio)
    formats=set(info["format"]["format_name"].split(","))
    if not formats.intersection({"mp3","wav","ogg"}) or not any(s["codec_type"]=="audio" for s in info["streams"]):
        raise ValueError("Unsupported audio container")
    duration=float(inspect(video)["format"]["duration"])
    if not 0<duration<=66:
        raise ValueError("Invalid video duration")
    fade=min(fade,duration/2)
    filters=f"volume={volume},apad,atrim=duration={duration}"
    if fade:
        filters+=f",afade=t=in:d={fade},afade=t=out:st={duration-fade}:d={fade}"
    cmd=[ffmpeg,"-nostdin","-v","error","-n","-protocol_whitelist","file,pipe","-i",str(video.resolve())]
    if loop:
        cmd+=["-stream_loop","-1"]
    cmd+=["-protocol_whitelist","file,pipe","-i",str(audio.resolve()),"-map","0:v:0","-map","1:a:0","-af",filters,"-c:v","copy","-c:a","aac","-b:a","128k","-ar","48000","-ac","2","-threads","2","-t",str(duration),"-metadata","comment=Audio license: "+license_note,"-movflags","+faststart",str(output.resolve())]
    subprocess.run(cmd,check=True,timeout=90,stdin=subprocess.DEVNULL)
