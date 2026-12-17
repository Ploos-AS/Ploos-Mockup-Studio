import json
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path
from PIL import Image
from renderer.video import render

class VideoTests(unittest.TestCase):
    @unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe"),"FFmpeg unavailable")
    def test_video(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            src=root/"image.png"
            Image.new("RGBA",(200,300),"red").save(src)
            original=src.read_bytes()
            out=root/"video.mp4"
            render([src],out,1)
            info=json.loads(subprocess.check_output(["ffprobe","-v","error","-show_streams","-show_format","-of","json",str(out)]))
            self.assertEqual(len(info["streams"]),1)
            stream=info["streams"][0]
            self.assertEqual((stream["width"],stream["height"]),(1080,1920))
            self.assertEqual(stream["codec_name"],"h264")
            self.assertEqual(stream["pix_fmt"],"yuv420p")
            self.assertEqual(stream["r_frame_rate"],"30/1")
            self.assertAlmostEqual(float(info["format"]["duration"]),1,places=1)
            self.assertEqual(src.read_bytes(),original)
            with self.assertRaises(ValueError):
                render([src],out)
