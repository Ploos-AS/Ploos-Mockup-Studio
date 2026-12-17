import json
import shutil
import tempfile
import unittest
import zipfile
from pathlib import Path
from PIL import Image
from renderer.video import render
from renderer.video_package import build,digest

@unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe"),"FFmpeg unavailable")
class VideoPackageTests(unittest.TestCase):
    def test_package(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            image=root/"image.png"
            Image.new("RGB",(100,100),"blue").save(image)
            video=root/"video.mp4"
            render([image],video,1,"square")
            catalog=root/"catalog.json"
            catalog.write_text(json.dumps({"products":[{"product_id":"p1","store":"test","title":"Test","url":"https://example.com"}]}))
            row=dict(status="success",artwork="a",brand="test",preset="square",output="video.mp4",sha256=digest(video))
            manifest=root/"manifest.json"
            manifest.write_text(json.dumps([row]))
            out=root/"package.zip"
            build(catalog,"p1",root,out,"a",alt="Blue product")
            with zipfile.ZipFile(out) as z:
                self.assertIn("square/video.mp4",z.namelist())
                self.assertIn("thumbnails/square.jpg",z.namelist())
                self.assertIsNone(z.testzip())
            row["sha256"]="0"*64
            manifest.write_text(json.dumps([row]))
            with self.assertRaises(ValueError):
                build(catalog,"p1",root,root/"bad.zip","a",alt="Blue product")
            self.assertFalse((root/"bad.zip").exists())
