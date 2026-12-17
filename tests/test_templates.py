import json
import tempfile
import unittest
from pathlib import Path
from PIL import Image
from renderer.templates import render_template

class TemplateTests(unittest.TestCase):
    def test_mask_and_perspective(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            Image.new("RGBA",(100,100),"white").save(root/"base.png")
            Image.new("RGBA",(20,20),"red").save(root/"art.png")
            Image.new("L",(100,100),0).save(root/"mask.png")
            cfg = dict(schema_version=1,canvas_width=100,canvas_height=100,
                       print_quad=[[20,20],[80,25],[75,80],[25,75]],
                       assets={"base":"base.png","mask":"mask.png"})
            manifest = root/"template.json"
            manifest.write_text(json.dumps(cfg))
            render_template(manifest,root/"art.png",root/"masked.png")
            with Image.open(root/"masked.png") as im:
                self.assertEqual(im.getpixel((50,50)),(255,255,255,255))
            del cfg["assets"]["mask"]
            manifest.write_text(json.dumps(cfg))
            render_template(manifest,root/"art.png",root/"out.png")
            with Image.open(root/"out.png") as im:
                self.assertEqual(im.getpixel((50,50)),(255,0,0,255))
                self.assertEqual(im.getpixel((0,0)),(255,255,255,255))
            cfg["assets"]["base"] = "../outside.png"
            manifest.write_text(json.dumps(cfg))
            with self.assertRaises(ValueError):
                render_template(manifest,root/"art.png",root/"bad.png")

    def test_displacement(self):
        from renderer.templates import displace
        layer = Image.new("RGBA",(20,20))
        layer.putpixel((10,10),(255,0,0,255))
        neutral = Image.new("RGB",(20,20),(128,128,0))
        self.assertEqual(displace(layer,neutral,8).tobytes(),layer.tobytes())
        shifted = Image.new("RGB",(20,20),(192,128,0))
        self.assertEqual(displace(layer,shifted,8).getpixel((6,10)),(255,0,0,255))
        with self.assertRaises(ValueError):
            displace(layer,neutral,100)
