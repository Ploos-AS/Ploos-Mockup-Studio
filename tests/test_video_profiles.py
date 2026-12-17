import unittest
import tempfile
import shutil
import subprocess
import json
from pathlib import Path
from PIL import Image
from renderer.video import PROFILES, render

class ProfileTests(unittest.TestCase):
    def test_invalid(self):
        with self.assertRaises(ValueError):
            render([], "unused.mp4", profile="unknown")
    @unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe"),"FFmpeg unavailable")
    def test_profiles(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            src=root/"source.png"
            Image.new("RGBA",(200,300),"red").save(src)
            for profile in ("pinterest-video","instagram-feed","square","youtube-landscape"):
                with self.subTest(profile=profile):
                    out=root/(profile+".mp4")
                    render([src],out,1,profile,"crop","#123456")
                    info=json.loads(subprocess.check_output(["ffprobe","-v","error","-show_streams","-of","json",str(out)]))
                    stream=info["streams"][0]
                    self.assertEqual((stream["width"],stream["height"]),PROFILES[profile])
