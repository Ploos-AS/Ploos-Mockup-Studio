import json
import sqlite3
import tempfile
import unittest
from pathlib import Path
from PIL import Image
from renderer.batch import batch

class BatchTests(unittest.TestCase):
    def test_batch(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            art=root/"art"
            art.mkdir()
            Image.new("RGBA",(10,10),"red").save(art/"good.png")
            (art/"bad.png").write_text("invalid")
            base=root/"base.png"
            Image.new("RGBA",(40,40),"white").save(base)
            cfg=dict(schema_version=1,canvas_width=40,canvas_height=40,print_quad=[[5,5],[35,5],[35,35],[5,35]],assets={"base":"base.png"})
            db=root/"templates.sqlite3"
            with sqlite3.connect(db) as conn:
                conn.execute("CREATE TABLE templates (id TEXT PRIMARY KEY, manifest TEXT, image BLOB)")
                conn.execute("INSERT INTO templates VALUES (?,?,?)",("shirt",json.dumps(cfg),base.read_bytes()))
            out=root/"output"
            results=batch(db,art,out,["shirt"])
            self.assertEqual([r["status"] for r in results],["failed","success"])
            self.assertTrue((out/"shirt/0002.png").exists())
            self.assertEqual(json.loads((out/"manifest.json").read_text()),results)
            with self.assertRaises(FileExistsError):
                batch(db,art,out,["shirt"])
