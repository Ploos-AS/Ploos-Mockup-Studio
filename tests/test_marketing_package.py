import json
import tempfile
import unittest
import zipfile
from pathlib import Path
from PIL import Image
from renderer.marketing_package import build

class PackageTests(unittest.TestCase):
    def test_package(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            catalog=root/"catalog.json"
            catalog.write_text(json.dumps({"products":[{"product_id":"1","store":"cattees","title":"Cat","url":"https://example.com/cat"}]}))
            src=root/"exports"
            src.mkdir()
            Image.new("RGB",(1000,1500),"white").save(src/"pin.png")
            (src/"manifest.json").write_text(json.dumps([{"status":"success","artwork":"cat.png","brand":"cattees","preset":"pinterest-pin","output":"pin.png"}]))
            out=root/"package.zip"
            build(catalog,"1",src,out,"cat.png",alt="Cat design on shirt")
            with zipfile.ZipFile(out) as z:
                self.assertIn("pinterest/pinterest-pin-001.png",z.namelist())
                self.assertIn("https://example.com/cat",z.read("captions.txt").decode())
                self.assertIsNone(z.testzip())
            with self.assertRaises(ValueError):
                build(catalog,"1",src,root/"wrong.zip","dog.png",alt="Dog")
