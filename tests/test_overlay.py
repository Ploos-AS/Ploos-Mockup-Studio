import tempfile
import unittest
from pathlib import Path
from PIL import Image
from renderer.overlay import compose

class OverlayTests(unittest.TestCase):
    def test_compose(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            source=root/"source.png"
            Image.new("RGB",(1000,1500),"white").save(source)
            original=source.read_bytes()
            logo=root/"logo.png"
            Image.new("RGBA",(100,100),"red").save(logo)
            out=root/"out.png"
            profile={"url":"https://example.com","colors":{"overlay":"#111111","text":"#ffffff"}}
            compose(source,out,profile,"Product","Campaign",logo)
            with Image.open(out) as im:
                self.assertEqual(im.size,(1000,1500))
                self.assertNotEqual(im.getpixel((61,121)),(255,255,255))
                self.assertEqual(im.getpixel((500,750)),(255,255,255))
            self.assertEqual(source.read_bytes(),original)
            with self.assertRaises(FileExistsError):
                compose(source,out,profile)
