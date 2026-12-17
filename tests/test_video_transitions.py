import unittest
import tempfile
import shutil
import subprocess
from pathlib import Path
from PIL import Image
from renderer.video import TRANSITIONS, transition_graph, render

class TransitionTests(unittest.TestCase):
    def test_graph(self):
        for name in TRANSITIONS:
            graph=transition_graph(2,3,name,0.4,"fps=30,format=yuv420p")
            self.assertEqual(graph is None,name=="cut")
        with self.assertRaises(ValueError):
            transition_graph(2,1,"crossfade",0.9,"fps=30")
    @unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe"),"FFmpeg unavailable")
    def test_crossfade(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            a,b=root/"a.png",root/"b.png"
            Image.new("RGB",(100,100),"red").save(a)
            Image.new("RGB",(100,100),"blue").save(b)
            out=root/"out.mp4"
            render([a,b],out,1,"square",transition="crossfade",transition_seconds=0.4)
            duration=subprocess.check_output(["ffprobe","-v","error","-show_entries","format=duration","-of","default=nw=1:nk=1",str(out)])
            self.assertAlmostEqual(float(duration),1.6,places=1)
