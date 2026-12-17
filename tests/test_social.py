import tempfile
import unittest
from pathlib import Path
from PIL import Image
from renderer.social import export, PRESETS

class SocialTests(unittest.TestCase):
    def test_presets(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            source=root/"source.png"
            Image.new("RGBA",(200,100),"red").save(source)
            original=source.read_bytes()
            for preset,size in PRESETS.items():
                out=root/(preset+".jpg")
                export(source,out,preset)
                with Image.open(out) as im:
                    self.assertEqual(im.size,size)
                    self.assertEqual(im.mode,"RGB")
                    self.assertTrue(im.info.get("icc_profile"))
            out=root/"crop.png"
            export(source,out,"pinterest-pin","crop")
            with Image.open(out) as im:
                self.assertEqual(im.getpixel((0,0)),(255,0,0))
            self.assertEqual(source.read_bytes(),original)
            with self.assertRaises(ValueError):
                export(source,source,"pinterest-pin")
