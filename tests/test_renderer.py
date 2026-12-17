import tempfile
import unittest
from pathlib import Path
from PIL import Image
from renderer.__main__ import render

class RenderTests(unittest.TestCase):
    def test_render(self):
        with tempfile.TemporaryDirectory() as tmp:
            base, art, out = [Path(tmp)/name for name in ("base.png","art.png","out.png")]
            Image.new("RGBA",(100,100),"white").save(base)
            Image.new("RGBA",(20,10),(255,0,0,128)).save(art)
            original = base.read_bytes()
            render(base,art,out,(20,20,60,60))
            with Image.open(out) as result:
                self.assertEqual(result.getpixel((0,0)),(255,255,255,255))
                self.assertEqual(result.getpixel((50,50)),(255,127,127,255))
            self.assertEqual(base.read_bytes(),original)
            with self.assertRaises(ValueError):
                render(base,art,base,(0,0,10,10))
            with self.assertRaises(ValueError):
                render(base,art,out,(90,90,20,20))
            with self.assertRaises(FileExistsError):
                render(base,art,out,(0,0,10,10))
