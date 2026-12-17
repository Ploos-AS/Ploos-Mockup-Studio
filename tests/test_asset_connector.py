import hashlib
import json
import tempfile
import unittest
from pathlib import Path
from PIL import Image
from renderer.asset_connector import transfer

class ConnectorTests(unittest.TestCase):
    def test_transfer(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            src=root/"source"
            src.mkdir()
            image=src/"master.png"
            Image.new("RGBA",(100,100),"red").save(image)
            raw=image.read_bytes()
            manifest={"collection_id":"TEST","assets":[{"id":"TEST-001","status":"produced","source":"master.png","sha256":hashlib.sha256(raw).hexdigest()}]}
            (src/"manifest.json").write_text(json.dumps(manifest))
            out=root/"out"
            result=transfer(src,out)
            self.assertEqual(result[0]["output"],"TEST-001.png")
            self.assertEqual(image.read_bytes(),raw)
            self.assertTrue((out/"handoff.json").exists())
            with self.assertRaises(FileExistsError):
                transfer(src,out)
            manifest["assets"][0]["sha256"]="0"*64
            (src/"manifest.json").write_text(json.dumps(manifest))
            with self.assertRaises(ValueError):
                transfer(src,root/"bad")
