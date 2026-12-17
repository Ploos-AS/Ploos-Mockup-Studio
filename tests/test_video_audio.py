import json
import shutil
import subprocess
import tempfile
import unittest
import wave
from pathlib import Path
from PIL import Image
from renderer.video import render
from renderer.video_audio import attach

class AudioTests(unittest.TestCase):
    def test_license(self):
        with self.assertRaises(ValueError):
            attach("video.mp4","audio.wav","out.mp4","")
    @unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe"),"FFmpeg unavailable")
    def test_audio(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            image=root/"image.png"
            Image.new("RGB",(100,100),"red").save(image)
            audio=root/"audio.wav"
            with wave.open(str(audio),"wb") as wav:
                wav.setnchannels(1)
                wav.setsampwidth(2)
                wav.setframerate(8000)
                wav.writeframes(bytes(8000))
            out=root/"out.mp4"
            render([image],out,1,"square",audio=audio,audio_license="Original synthetic test audio")
            info=json.loads(subprocess.check_output(["ffprobe","-v","error","-show_streams","-show_format","-of","json",str(out)]))
            self.assertEqual({s["codec_name"] for s in info["streams"]},{"h264","aac"})
            self.assertAlmostEqual(float(info["format"]["duration"]),1,places=1)
            self.assertIn("Original synthetic test audio",info["format"]["tags"]["comment"])
