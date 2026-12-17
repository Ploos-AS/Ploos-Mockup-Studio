import tempfile
import unittest
from pathlib import Path
from PIL import Image
from renderer.video_brand import watermark,end_card

class BrandVideoTests(unittest.TestCase):
    def test_card(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            logo=root/"logo.png"
            Image.new("RGBA",(100,100),"red").save(logo)
            canvas=Image.new("RGBA",(1080,1920))
            watermark(canvas,logo,opacity=0.5)
            self.assertEqual(canvas.getchannel("A").getextrema(),(0,128))
            out=root/"end.png"
            end_card(out,1080,1920,logo,"example.com",qr_url="https://example.com")
            with Image.open(out) as im:
                self.assertEqual(im.size,(1080,1920))
            with self.assertRaises(ValueError):
                end_card(out,1080,1920,qr_url="http://example.com")
