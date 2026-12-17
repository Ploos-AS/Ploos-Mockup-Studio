import json
import tempfile
import unittest
from pathlib import Path
from PIL import Image
from renderer.brands import operate as brands
from renderer.assets import operate as assets
from renderer.branded_batch import run

class BrandedBatchTests(unittest.TestCase):
    def test_campaign(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            db=root/"studio.sqlite3"
            brands(db,"add",{"id":"shop","name":"Shop","url":"https://example.com","presets":["pinterest-pin"]})
            src=root/"mockups"
            src.mkdir()
            image=src/"one.png"
            Image.new("RGB",(200,300),"white").save(image)
            original=image.read_bytes()
            (src/"manifest.json").write_text(json.dumps([{"status":"success","output":"one.png"}]))
            logo=root/"logo.png"
            Image.new("RGBA",(40,40),"red").save(logo)
            meta=assets(db,"add",source=logo,kind="logo",name="Logo",license="Test",brand="shop")
            out=root/"campaign"
            result=run(db,"shop",src,out,campaign="New collection",logo=meta["digest"])
            self.assertEqual(result[0]["status"],"success")
            with Image.open(out/"pinterest-pin/0001.png") as im:
                self.assertEqual(im.size,(1000,1500))
            self.assertEqual(image.read_bytes(),original)
            self.assertEqual(json.loads((out/"manifest.json").read_text()),result)
            with self.assertRaises(FileExistsError):
                run(db,"shop",src,out)
