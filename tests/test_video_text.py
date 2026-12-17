import tempfile
import unittest
import shutil
from pathlib import Path
from PIL import Image
from renderer.video_text import layer
from renderer.video import render

class VideoTextTests(unittest.TestCase):
    def test_layer(self):
        with tempfile.TemporaryDirectory() as tmp:
            out=Path(tmp)/"text.png"
            layer(out,1080,1920,title="New collection",website="freshteez.no")
            with Image.open(out) as im:
                self.assertEqual(im.mode,"RGBA")
                self.assertEqual(im.getpixel((0,0))[3],0)
                self.assertIsNotNone(im.getbbox())
            with self.assertRaises(ValueError):
                layer(out,1080,1920,title="x"*161)
    @unittest.skipUnless(shutil.which("ffmpeg"),"FFmpeg unavailable")
    def test_render(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            src=root/"source.png"
            Image.new("RGB",(100,100),"red").save(src)
            out=root/"video.mp4"
            render([src],out,1,"square",title="New",text_fade=0.2)
            self.assertGreater(out.stat().st_size,0)
