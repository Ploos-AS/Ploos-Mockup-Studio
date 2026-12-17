import unittest
import tempfile
import shutil
import subprocess
from pathlib import Path
from PIL import Image
from renderer.video import MOTIONS, motion_filter, render

class MotionTests(unittest.TestCase):
    def test_filters(self):
        for motion in MOTIONS:
            self.assertTrue(motion_filter(motion,1,1080,1080))
        with self.assertRaises(ValueError):
            motion_filter("invalid",1,1080,1080)
    @unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe"),"FFmpeg unavailable")
    def test_duration(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            src=root/"source.png"
            Image.new("RGB",(200,300),"red").save(src)
            out=root/"motion.mp4"
            render([src,src],out,1,"square",motion="ken-burns")
            duration=subprocess.check_output(["ffprobe","-v","error","-show_entries","format=duration","-of","default=nw=1:nk=1",str(out)])
            self.assertAlmostEqual(float(duration),2,places=1)
