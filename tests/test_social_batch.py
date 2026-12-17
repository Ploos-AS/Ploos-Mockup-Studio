import tempfile
import unittest
import json
from pathlib import Path
from PIL import Image
from renderer.social_batch import batch

class SocialBatchTests(unittest.TestCase):
    def test_batch(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            source=root/"mockups"
            source.mkdir()
            im=source/"one.png"
            Image.new("RGB",(80,100),"blue").save(im)
            original=im.read_bytes()
            rows=[{"status":"success","output":"one.png","artwork":"design.png","template":"shirt"},{"status":"failed","output":"missing.png"}]
            (source/"manifest.json").write_text(json.dumps(rows))
            out=root/"social"
            result=batch(source,out,["pinterest-pin","instagram-square"])
            self.assertEqual(len(result),2)
            self.assertTrue(all(r["status"]=="success" for r in result))
            self.assertEqual(json.loads((out/"manifest.json").read_text()),result)
            with Image.open(out/"pinterest-pin/0001.jpg") as img:
                self.assertEqual(img.size,(1000,1500))
            self.assertEqual(im.read_bytes(),original)
            with self.assertRaises(FileExistsError):
                batch(source,out,["pinterest-pin"])
            rows[0]["output"]="../outside.png"
            (source/"manifest.json").write_text(json.dumps(rows))
            with self.assertRaises(ValueError):
                batch(source,root/"invalid",["pinterest-pin"])
